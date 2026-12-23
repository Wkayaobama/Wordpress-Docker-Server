"""Create an isolated local WordPress install, exercise an Atomic page, then remove this lab."""
import argparse
import hashlib
import json
import os
import secrets
import shutil
import sys
from pathlib import Path

from trace import Adapter, HERE, Project, Stop, command, require, run, trace


BOOT = b"""<?php
if (getenv('WP_ENVIRONMENT_TYPE')!=='local' || get_bloginfo('name')!=='Loop exercise') {
    WP_CLI::error('Wrong site');
}
(new \\Elementor\\Modules\\AtomicWidgets\\OptIn\\Opt_In())->opt_in_v4();
$ok=\\Elementor\\MCP\\Composer\\Admin\\McpSettingsController::set_enabled(true);
if (is_wp_error($ok)) { WP_CLI::error('MCP unavailable'); }
$u=get_user_by('login','lab_editor');
$pw=WP_Application_Passwords::create_new_application_password($u->ID,['name'=>'ephemeral lab']);
if (is_wp_error($pw)) { WP_CLI::error('Local authentication unavailable'); }
echo wp_json_encode(['url'=>rest_url('mcp/mcp-adapter-default-server'),
    'authorization'=>'Basic '.base64_encode($u->user_login.':'.$pw[0])]);
"""


def component_roundtrip(site, adapter, block):
    # A separate page and writer. Never mix raw HTML into the Atomic document.
    draft = site.wp('post','create','-','--post_type=page','--post_status=draft','--post_title=Workshop',
                    '--user=lab_editor','--porcelain',stdin=block,stage='Import a local block into a lab draft')
    require(draft.isdigit(), 'Expected the new block page ID.')
    pid = int(draft)
    site.wp('post','meta','update',draft,'_wp_page_template','elementor_canvas',stage='Set Canvas on the new draft')
    state = site.observe(pid)
    require(state['status']=='draft' and not state['builderMode'] and state['template']=='elementor_canvas'
            and state['contentHash']==hashlib.sha256(block).hexdigest(), 'Stored block or template mismatch.')
    print('WP-CLI confirmed the exact PHP export in a separate draft',pid,flush=True)
    site.wp('post','update',draft,'--post_status=publish','--user=lab_editor',stage='Publish local block sample')
    report = trace(site,adapter,pid,workshop=True)
    require(report['wp']['contentHash']==state['contentHash'],'Block changed on publication.')
    print(json.dumps(report,indent=2),flush=True)


def rehearse(site, block):
    print('Provisioning synthetic WordPress data on',site.origin,flush=True)
    site.wp('core','install','--title=Loop exercise','--admin_user=lab_editor',
            '--admin_email=lab@example.test','--skip-email','--prompt=admin_password',
            stdin=(secrets.token_hex(24)+'\n').encode(),stage='Install WordPress')
    site.wp('rewrite','structure','/%postname%/','--hard',stage='Enable pretty permalinks')
    site.wp('plugin','install','elementor','--version=4.4.0','--activate',stage='Install Elementor 4.4.0')
    config = json.loads(site.wp('eval-file','-',stdin=BOOT,stage='Enable Atomic and local MCP'))
    adapter = Adapter(site.origin,config)
    print('MCP discovery',adapter.protocol,len(adapter.tools),adapter.guidelines(),flush=True)
    schemas = adapter.read('elementor-get-widget-schemas',widget_type=['e-heading'])
    require({'title','tag'} <= schemas['schemas']['e-heading']['properties'].keys(), 'Heading schema changed.')

    def lab_call(name, **arguments):
        require(name in ('elementor-create-page','elementor-build-composition','elementor-publish-document')
                and name in adapter.tools,'Missing sandbox operation.')
        schema = adapter.tools[name]
        require(set(schema.get('required',[]))<=arguments.keys()<=schema['properties'].keys(), 'Schema mismatch.')
        result = adapter.rpc('tools/call',{'name':name,'arguments':arguments})
        require(not result.get('isError'),name+' reported a tool error.')
        return result['structuredContent'] if 'structuredContent' in result else json.loads(result['content'][0]['text'])

    result = lab_call('elementor-create-page',title='Field notes',post_type='page',template='elementor_canvas')
    pid = result.get('id')
    require(type(pid) is int and pid>0, 'Missing ID in create-page response.')
    baseline = site.observe(pid)
    require(baseline['builderMode'] and baseline['template']=='elementor_canvas'
            and baseline['status']=='draft', 'Expected a new Elementor Canvas draft.')
    print('WP-CLI confirmed new Canvas draft',pid,flush=True)
    marker = 'Field journal'
    spec = dict(post_id=pid,xml_structure='<e-heading configuration-id="title"/>',
                element_config={'title':{'title':marker,'tag':'h1'}})
    lab_call('elementor-build-composition',**spec,dry_run=True)
    require(site.observe(pid)==baseline,'Dry run changed tracked fields.')
    print('Dry run left the observed fields unchanged.',flush=True)
    created = lab_call('elementor-build-composition',**spec,dry_run=False)
    ids = created.get('root_element_ids',[])
    require(len(ids)==1,'Expected exactly one inserted root.')
    stored = site.observe(pid)
    require(stored['status']=='draft' and stored['elementorHash']!=baseline['elementorHash']
            and stored['roots']==1, 'Draft tree was not persisted as expected.')
    structure = adapter.read('elementor-get-page-structure',post_id=pid,element_id=ids[0],include_content=True)
    require(marker in json.dumps(structure), 'Missing heading on MCP reread.')
    print('One new root, heading confirmed through MCP. Publishing only in this lab.',flush=True)
    lab_call('elementor-publish-document',post_id=pid)
    report = trace(site,adapter,pid,expected=marker)
    require(report['wp']['elementorHash']==stored['elementorHash'],'Document changed during publish.')
    print(json.dumps(report,indent=2),flush=True)
    if block:
        component_roundtrip(site,adapter,block)
    adapter.http.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--disposable',action='store_true',required=True,
                        help='Create a new local Docker project and discard its data on exit.')
    parser.add_argument('--overview',type=Path,help='Optional trusted PHP exercise overview.wp.html')
    options = parser.parse_args()
    block = None
    if options.overview:
        require(options.overview.name=='overview.wp.html' and options.overview.stat().st_size<150000,
                'Only the workshop overview.wp.html example is expected.')
        block = options.overview.read_bytes().replace(b'\r\n',b'\n').strip()
        require(block.startswith(b'<!-- wp:html -->') and block.endswith(b'<!-- /wp:html -->')
                and block.count(b'id="ws-overview"')==1, 'Select the trusted workshop example.')
    require(shutil.disk_usage(HERE).free >= 2 * 1024**3,
            'Low local disk space. Check the host and Docker data volume before retrying.')
    project = 'wploop'+secrets.token_hex(8)
    env = {k:v for k,v in os.environ.items() if not k.startswith('COMPOSE_')}
    env.update(LOOP_DB=secrets.token_hex(24),LOOP_ROOT=secrets.token_hex(24),COMPOSE_DISABLE_ENV_FILE='1')
    site = Project(project,HERE/'sandbox.yaml',env)
    for kind in ('container','volume','network'):
        options = ['--all'] if kind=='container' else []
        require(not command(['docker',kind,'ls',*options,'--quiet','--filter',
                             'label=com.docker.compose.project='+project],env,'Check isolated project'),
                'Project collision. Stopping before setup.')
    print('Temporary project',project,flush=True)
    try:
        site.compose('up','--wait','--wait-timeout','160','db','wp',timeout=300,stage='Start isolated project')
        site.bind()
        rehearse(site, block)
    finally:
        failed = sys.exc_info()[0] is not None
        try:
            site.compose('down','--volumes',stage='Remove isolated lab',timeout=150)
            print('Removed disposable project and volumes',project,flush=True)
        except Exception:
            print('Cleanup failed for',project,'— see the recovery instructions.',file=sys.stderr)
            if not failed:
                raise


if __name__=='__main__':
    run(main)

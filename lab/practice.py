"""Persistent local companion for lab.ps1. Never load the hosted project environment."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import socket
import sys

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT/'.agents/skills/wordpress-render-loop/scripts'
sys.path.insert(0, str(SCRIPTS))
from trace import Adapter, Project, command, require, run, trace
from rehearsal import BOOT

WORK = ROOT/'.local/wp-lab'
STATE = WORK/'state.dpapi'
PORT = 8093
ORIGIN = f'http://127.0.0.1:{PORT}'


def protect(data, decrypt=False):
    # Same Windows user as the PowerShell entry point. Pass data through pipes, never arguments.
    transform = ('ConvertTo-SecureString -String $inputText | ConvertFrom-SecureString -AsPlainText'
                 if decrypt else 'ConvertTo-SecureString -String $inputText -AsPlainText -Force | ConvertFrom-SecureString')
    script = "$ErrorActionPreference='Stop';$inputText=[Console]::In.ReadToEnd();"+transform
    return command(['pwsh','-NoProfile','-NonInteractive','-Command',script],os.environ.copy(),
                   'Read protected state' if decrypt else 'Protect state',data.encode())


def save(state):
    tmp = STATE.with_suffix('.tmp')
    with tmp.open('w', encoding='ascii') as stream:
        stream.write(protect(json.dumps(state)))
        stream.flush()
        os.fsync(stream.fileno())
    tmp.replace(STATE)


def setup(action):
    env = {k:v for k,v in os.environ.items() if not k.startswith('COMPOSE_')}
    fresh = not STATE.exists()
    if fresh:
        require(action=='start','Run .\\lab.ps1 start first.')
        require(not (WORK/'project').exists(), 'Protected state is missing. Preserve and reconcile the existing lab.')
        state = dict(project='wppractice-'+secrets.token_hex(6),db=secrets.token_hex(24),
                     root=secrets.token_hex(24),admin=secrets.token_hex(24))
    else:
        state = json.loads(protect(STATE.read_text(encoding='ascii'),decrypt=True))
    name = state['project']
    require(re.fullmatch('wppractice-[0-9a-f]{12}',name),'Unexpected practice project.')
    env.update(COMPOSE_DISABLE_ENV_FILE='1',LOOP_DB=state['db'],LOOP_ROOT=state['root'])
    site = Project(name,SCRIPTS/'sandbox.yaml',env)
    site.cmd.extend(['--file',str(ROOT/'lab/port.yaml')])
    label = 'label=com.docker.compose.project='+name
    volumes = set(command(['docker','volume','ls','-q','--filter',label],env,'Check volumes').splitlines())
    if fresh:
        require(not volumes and not site.compose('ps','-qa'),'Practice project collision.')
        with socket.socket() as sock:
            require(sock.connect_ex(('127.0.0.1',PORT))!=0,'Port 8093 is already in use. No project started.')
        save(state)
        (WORK/'project').write_text(name,encoding='ascii')
    elif state.get('installed') and action!='stop':
        require(volumes=={name+'_database',name+'_files'},'Practice volumes changed. Check Docker context and backups.')
    print('Practice project',name, flush=True)
    if action=='stop':
        site.compose('stop','wp','db',stage='Stop practice services')
        print('Stopped. The two lab volumes and your editable files are retained.')
        return None,None
    if action=='start':
        print('Starting the private database and WordPress on',ORIGIN,flush=True)
        site.compose('up','-d','--wait','--wait-timeout','180','db','wp',stage='Start practice services',timeout=400)
    site.bind(PORT)
    return site,state


def bootstrap(site,state):
    if not state.get('installed'):
        print('Installing local WordPress and enabling the Atomic editor.',flush=True)
        site.wp('core','install','--title=Loop exercise','--admin_user=lab_editor',
                '--admin_email=lab@example.test','--skip-email','--prompt=admin_password',
                stdin=(state['admin']+'\n').encode(),stage='Install practice WordPress')
        require(site.wp('option','get','home')==ORIGIN,'Unexpected home. No configuration changes.')
        site.wp('rewrite','structure','/%postname%/','--hard')
        site.wp('plugin','install','elementor','--version=4.4.0','--activate',stage='Install Elementor')
        require(site.wp('plugin','get','elementor','--field=version')=='4.4.0','Unexpected Elementor version.')
        previous=site.wp('user','application-password','list','lab_editor','--field=name',stage='Check previous credentials')
        require('ephemeral lab' not in previous.splitlines(),
                'An earlier setup issued a password. Reconcile it in the local user profile before retrying.')
        config = json.loads(site.wp('eval-file','-',stdin=BOOT,stage='Enable Atomic and MCP'))
        state.update(installed=True,mcp=config)
        save(state)


def call(client,name,**values):
    require(name in ('elementor-create-page','elementor-build-composition','elementor-publish-document')
            and name in client.tools,'Required lab tool missing.')
    schema = client.tools[name]
    require(set(schema.get('required',[]))<=values.keys()<=schema['properties'].keys(),'Tool schema changed.')
    result = client.rpc('tools/call',dict(name=name,arguments=values))
    require(not result.get('isError'),name+' failed. Inspect the lab before retrying.')
    return result['structuredContent'] if 'structuredContent' in result else json.loads(result['content'][0]['text'])


def source_block():
    data = (WORK/'preview/overview.wp.html').read_bytes().replace(b'\r\n',b'\n').strip()
    require(data.startswith(b'<!-- wp:html -->') and data.endswith(b'<!-- /wp:html -->')
            and data.count(b'id="ws-overview"')==1, 'Build a single workshop block.')
    return data,hashlib.sha256(data).hexdigest()


def example(site,state,client,key):
    if state.get(key+'Ready'):
        return
    atomic = key=='atomic'
    title = 'Field notes' if atomic else 'Workshop'
    block,digest = source_block()
    if key not in state:
        # Catch a creation that committed before the previous client was interrupted.
        ids = site.wp('post','list','--post_type=page','--post_status=any','--title='+title,'--field=ID').split()
        require(not ids or (state.get('creating')==key and len(ids)==1),'Conflicting practice page. Inspect wp-admin.')
        if ids:
            pid = int(ids[0])
        else:
            state['creating']=key
            save(state)
            if atomic:
                pid = call(client,'elementor-create-page',title=title,post_type='page',template='elementor_canvas')['id']
            else:
                pid = int(site.wp('post','create','-','--post_type=page','--post_status=draft','--post_title='+title,
                                  '--user=lab_editor','--porcelain',stdin=block))
        require(type(pid) is int and pid>0,'Expected one new page ID.')
        state[key]=pid
        state.pop('creating',None)
        save(state)
    pid = state[key]
    page = site.observe(pid)
    require(page['status'] in ('draft','publish') and page['builderMode']==atomic,'Inspect the unfinished page.')
    if atomic:
        require(page['template']=='elementor_canvas','Unexpected Atomic template.')
        if not page['roots']:
            require(page['status']=='draft' and (page['roots']==0 or not page['elementorHash']),
                    'Expected an empty draft.')
            schemas=client.read('elementor-get-widget-schemas',widget_type=['e-heading'])
            require({'tag','title'}<=schemas['schemas']['e-heading']['properties'].keys(),'Heading schema changed.')
            spec=dict(post_id=pid,xml_structure='<e-heading configuration-id="title"/>',
                      element_config={'title':{'title':'Field journal','tag':'h1'}})
            call(client,'elementor-build-composition',**spec,dry_run=True)
            require(site.observe(pid)==page,'Dry run changed the draft.')
            call(client,'elementor-build-composition',**spec,dry_run=False)
        roots=client.read('elementor-get-page-structure',post_id=pid)['elements']
        require(len(roots)==1,'Unexpected Atomic root count, no additional content appended.')
        tree=client.read('elementor-get-page-structure',post_id=pid,element_id=roots[0]['id'],include_content=True)
        require('Field journal' in json.dumps(tree),'The initial practice heading has changed.')
        if page['status']=='draft':
            call(client,'elementor-publish-document',post_id=pid)
    else:
        require(page['contentHash']==digest,'The pending workshop differs from the local source.')
        if page['status']=='draft':
            site.wp('post','meta','update',str(pid),'_wp_page_template','elementor_canvas')
            site.wp('post','update',str(pid),'--post_status=publish','--user=lab_editor')
        state['lastBlock']=digest
    saved=site.observe(pid)
    require(saved['public'] and saved['template']=='elementor_canvas' and saved['builderMode']==atomic
            and (saved['roots']==1 if atomic else saved['contentHash']==digest),'Practice page verification failed.')
    state[key+'Ready']=True
    save(state)
    print('Created',title,'as local page',pid,flush=True)


def apply_block(site,state):
    block,digest=source_block()
    pid=state['workshop']
    page=site.observe(pid)
    require(page['public'] and not page['builderMode'] and page['template']=='elementor_canvas',
            'Workshop status, template or editor changed. No update.')
    if page['contentHash']==digest:
        print('Workshop already matches. No page update.')
    else:
        require(page['contentHash']==state['lastBlock'],
                'Workshop has newer CMS edits. Compare them with the local source. No update.')
        # Recheck the target inside the same WP-CLI process that performs the update.
        editor = (ROOT/'lab/update-workshop.php').read_bytes()
        payload=editor.replace(b'__WORKSHOP_BASE64__',base64.b64encode(block))
        result=site.wp('eval-file','-',str(pid),state['lastBlock'],str(state['atomic']),
                       '--user=lab_editor',stdin=payload,stage='Guarded Workshop update')
        require(result=='updated' and site.observe(pid)['contentHash']==digest,'Read back the saved block before retrying.')
        print('Updated the local Workshop page only.',flush=True)
    state['lastBlock']=digest
    save(state)


def main():
    action=sys.argv[1]
    require(action in ('start','inspect','check','open','apply','stop'),'Use lab.ps1 help.')
    site,state=setup(action)
    if not site:
        return
    if action=='start':
        bootstrap(site,state)
    require(state.get('installed') and site.wp('option','get','home')==ORIGIN,'Run lab.ps1 start and check home.')
    # Keep WP-CLI available for diagnosis even if MCP discovery fails.
    if action=='inspect':
        for args in [('option','get','home'),('core','version'),('plugin','get','elementor','--field=version'),
                     ('post','list','--post_type=page','--fields=ID,post_status,post_name','--format=table')]:
            print('wp',*args,flush=True)
            print(site.wp(*args),flush=True)
        return
    client=Adapter(site.origin,state['mcp'])
    try:
        print('MCP',client.protocol,'|',len(client.tools),'tools |',client.guidelines()['available'],'resources',flush=True)
        if action=='start':
            example(site,state,client,'atomic')
            example(site,state,client,'workshop')
        require(state.get('atomicReady') and state.get('workshopReady'),'Start the practice site first.')
        if action=='apply':
            apply_block(site,state)
        reports={}
        for key in ('atomic','workshop'):
            pid=state[key]
            page=site.observe(pid)
            require(page['builderMode']==(key=='atomic') and page['template']=='elementor_canvas',
                    key+' changed editors or templates. Inspect wp-admin.')
            report=trace(site,client,pid,baseline=page,chrome_only=True,workshop=key=='workshop')
            require(all(b['h1']==b['rawH1']==1 for b in report['browser']),'Expected one H1 per practice page.')
            report['url']=page['url']
            reports[key]=report
            print(f"{key} | ID {pid} | Chrome 390 + 1280 px | {page['url']}",flush=True)
        (WORK/'report.json').write_text(json.dumps(reports,indent=2),encoding='utf8')
        if action=='start':
            (WORK/'ready').write_text(state['project'],encoding='ascii')
        print('Admin',ORIGIN+'/wp-admin/','| lab_editor | .\\lab.ps1 password')
        print('Next: edit .local\\wp-lab\\components\\content.json, then run .\\lab.ps1 build')
    finally:
        client.http.close()


if __name__=='__main__':
    run(main)

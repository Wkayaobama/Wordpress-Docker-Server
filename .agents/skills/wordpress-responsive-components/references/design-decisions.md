# Designing from an existing website

## Start with a visual diagnosis

Capture one full page and the actual problem area at a wide and a narrow width. Label the origin, role, template, viewport, active controls, motion preference, font loading and date. On WordPress compare the editor canvas, a true preview and a guest window. The admin bar, theme wrappers and mobile menu can all change the measurements. Record the headings, interaction order, destinations and assets the client is keeping. Use one or two adjacent sections as alignment references.

Use the browser's Elements and Computed views, or a project-owned browser test. For each problem record the element rectangle, owning wrapper, computed gap, padding, line height, object fit and applicable media rule. Compare the displayed crop with the original image. An image's declared width, file resolution, layout box and subject size answer four different questions. Color counts from source CSS alone cannot tell which rules won in a live theme.

If WordPress Site Delivery is available alongside this skill, its `inventory.py` classifies structure and links from a sanitized page, while `measure_layout.py` reports static computed styles and rectangles against JSON rules. Keep the same selectors for before/after reports. Dynamic interactions still need a browser with JavaScript. The example here runs independently.

## Make design choices explicit

| Observation | Decide and verify |
| --- | --- |
| Hero pushes the next step off screen | Confirm whether the brief permits resizing or replacing it. Try a fluid minimum height that accommodates real text. Inspect short landscape screens, focus outlines, focal crop and the start of the next section. Retain the existing story and imagery when the request is about proportions. |
| Neighbouring sections seem unrelated | Pick a shared frame from aligned content. Use one outer gutter, a section spacing scale and smaller internal gaps. Check the total distance between visible edges, including margins and line boxes. |
| White product backgrounds and unequal photo padding | Reserve the same image box for every card. Use contain for equipment. Adjust only the subject scale or inset per asset if the visual mass still differs. Never stretch the image. Check the smallest original in the enlarged view. |
| Text competes with the image | Identify a single focal point, one primary action, a clear heading and a readable paragraph measure. Try the actual longest title before reducing every type size. Verify contrast on every slide. |
| Contact or navigation disappears in Canvas | Find the source of the original header, form and footer. Give each one owner. Count them in the final response so adding a fallback cannot duplicate them. |
| Repeated design has one exception | Change a data record for copy or imagery, a variant for order or emphasis, a token for a repeated measurement. Create a new component when meaning or behavior changes. |

A useful proposal could read “Keep the three scenes and appointment link. Reduce the hero to a 330–480 px minimum-height range at normal text size. Keep the first heading readable and allow expansion with enlarged text. Reuse the same service introduction on five pages. Verify a single header, form and product grid on the homepage.” Label proposed values and obtain the appropriate scope before writing. This is an H2-Evo example.

## Interpret design guidance in context

In the local Elementor 4.4.0 sandbox, `elementor-list-resources` advertised `elementor://style/best-practices` and `elementor://wordpress/best-practices`. Inspect the returned schemas and read the available resources before an Atomic edit. They give guidance on typographic hierarchy, color, spatial rhythm, interaction, visual depth and reusable templates. They do not prove any particular rule was applied to production.

- **Typography.** Keep an existing recognizable display face when it carries the brand. Assign roles for title, section, body, label and controls. Check size, weight, line height, wrapping and family fallback separately. The resource cautions against default-looking typography. H2-Evo intentionally kept Roboto for body copy alongside Playfair headings for continuity. The exercise uses Georgia and a system stack so it can run offline.
- **Color.** Start with the supplied logo and approved existing palette. Separate ink, background, border, action, accent and focus roles. A bright brand blue can be an accent while a darker blue carries button text contrast. Measure actual foreground/background combinations, including hover and focus, with a contrast checker. Inspect image overlays on their lightest frames.
- **Spacing and depth.** Give the most important section room. Use surface or rule changes to distinguish a new purpose. Borders, repeated tiles, shadows and backgrounds should help the visitor see grouping. Do not add a card around every paragraph or copy brand-specific effects to another client.
- **Motion.** Preserve useful motion with a reachable pause control and a still reduced-motion state. Check the control actually pauses visible animation. Review the first video frame, controls, loading cost and the continuity of adjacent sections.
- **Templates.** Identify the repeating entity and its data owner. A whole template driven by post data can replace duplicated details when the host supports it. The PHP example reuses source functions at build time. A managed menu or dynamic block can respond to CMS edits between builds. No proprietary design suite is required for this exercise.

## Calculate the grid before choosing a breakpoint

Let `V` be the viewport width, `G` the outer gutter, `M` the maximum inner width, `g` the card gap and `N` the number of columns. For a full-width shell without an extra wrapper, compute `W = min(M, V − 2G)` and `card = (W − (N − 1)g) / N`. If a theme adds padding or a sidebar, use the measured inner width for `W`. Choose the largest column count that still fits the content, then inspect the actual text wrap and focus outlines.

| Layout | Width | Inner frame and result |
| --- | --- | --- |
| H2-Evo | 560 px | 20 px gutters, 520 px inner width, 18 px gap, two 251 px cards |
| H2-Evo | 1024 px | 24 px gutters, 976 px inner width, three 24 px gaps, four 226 px cards |
| Workshop exercise | 1024 px | At a 16 px root, 4vw gutters and 2vw gaps yield 942.08 px inside and four 220.16 px cards |
| Workshop exercise | 1440 px | The 72rem cap gives 1152 px inside. Three 24 px gaps leave four 270 px cards. |

The exercise's 208 px card floor is a test constraint for these labels. Its 640 px transition is a choice about composition, not the mathematically earliest possible change. In H2-Evo the grid changed at 560 px. Do not force a text/media pair, a navigation bar and a card grid to break at the same width.

Make one rule own section spacing. Keep source order meaningful without CSS. In a two-column reversed pair the illustration occupies the first cell, and content stays first in the DOM. Remove the placement at the single-column width. Set minimum track sizes to zero where appropriate. Limit paragraph measure, preserve focus outlines, and expose long words or translated labels in stress tests.

## Verify the correction

Change one record in a working copy of `scripts/content.json`. Give a card a much longer title and include an ampersand. Rebuild both pages. Confirm both show the new text, only one main heading remains on each page, anchors resolve to the correct section, and expanding all four disclosures preserves the next section's spacing. A change to the overview intro should leave the catalogue block byte-identical.

For screenshots, compare the same widths and interaction state. For measurements, check one pixel on each side of a breakpoint, plus normal device sizes. Report the selector, expected relation, measured difference and affected pages. A passing width suite leaves visual appeal, reading order with assistive technology, real-device input, font availability, zoom and content accuracy for separate review.

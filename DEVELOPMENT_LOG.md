# Development log

## Chapter 1 foundation

- Initialized a React and TypeScript application with Vite, using SVG and plain CSS. Vitest provides mathematical tests. Vite uses relative asset paths for later GitHub Pages deployment.
- Built a responsive Chapter 1 page with an SVG scatter plot, boundary sliders, accuracy, reset, and an interaction-gated explanation. Future chapter navigation is a placeholder.
- The fixed-seed dataset contains 40 inner points and 60 angularly stratified ring points. It is generated independently of React so future chapters can reuse the same observations.
- The classifier uses `cos(θ)x₁ + sin(θ)x₂ − d`, predicting Class 1 for nonnegative values. A parametric line is clipped against the plot rectangle; the square plot uses equal bounds on both axes.
- Tests cover deterministic generation, class counts, radial separation, geometric enclosure, predictions, accuracy, parameter changes, and line clipping. The geometric check verifies that every inner point lies on the interior side of each edge of the outer polygon, supporting the lack of a separating line.
- The explanation remains unlocked after a reset once the learner has moved a slider. Future chapters and direct manipulation are intentionally not implemented.
- Validation: `npm test` passed all five tests and `npm run build` passed. The initial dependency install reported security advisories; development tools were updated, and the install still reported six high-severity advisories. The first Vitest update also flagged a Node engine mismatch, so Vitest was set to version 4.1.12, which runs on the installed Node version.

## Chapter 2A: 3D visualization foundation

- Added Three.js 0.170, React Three Fiber 8, Drei 9.121, and matching Three.js TypeScript declarations. Fiber 8 pairs with the existing React 18 renderer.
- Added Chapter 2, a reusable typed 3D scatter plot, and labeled 3D axes. Chapter 2 shares the original concentric dataset and class colors with Chapter 1, and reuses the 2D scatter plot with its optional decision boundary omitted.
- Chapter navigation works in both directions, and Chapter 1's explanation provides a Continue to Chapter 2 button. Keeping Chapter 1 mounted preserves the sliders and explanation state across chapter switches.
- Data preparation copies each observation and appends mathematical height `z = 0`. The renderer maps mathematical `(x1, x2, z)` to Three.js world `(x1, z, -x2)`. World Y is up and negating world Z preserves handedness. Axis endpoints and marker centers use the same conversion and unit scale.
- Drei OrbitControls provides rotation, bounded zoom, and a camera reset. The plots stack on narrow screens.
- All seven tests passed, including two checks covering the original observations, zero height, and signed coordinate mapping. The production build passed. Vite reported a large JavaScript chunk after adding the 3D renderer. npm reported six high-severity advisories and a deprecation warning for Drei's transitive `three-mesh-bvh` dependency.
- Chrome displayed both Chapter 2 plots and the labeled 3D scene. Browser automation could not reliably deliver pointer gestures, so interactive orbit, zoom, and reset remain unverified in the browser.

## Chapter 2B: interactive feature transformations

- Added a selector for Original (`z = 0`), Linear (`z = x1 + x2`), Interaction (`z = x1 * x2`), and Radial quadratic (`z = x1² + x2²`). The equation and explanation update with the selection. Heights are always computed from the original 100 observations, and the 2D plot continues to use that original dataset.
- Each feature surface uses a 48 × 48 grid of triangulated cells over `[-3, 3] × [-3, 3]`. The same equation computes each mesh vertex and every marker height. The surface is translucent, and markers are drawn afterward so both classes stay visible. Replaced surface geometry is disposed.
- Retained unit scale on all axes and the mathematical-to-world mapping `(x1, x2, z) → (x1, z, -x2)`. Camera framing uses the horizontal domain and vertical extent, including the radial surface corners at `z = 18`. Changing the transformation establishes a new default orbit target and zoom for Reset Camera.
- All 17 tests passed, including signed numerical examples, preservation of observations, radial symmetry and nonnegativity, and equation checks for every mesh vertex and transformed observation. The production build passed with the existing bundle-size warning. Chrome displayed Chapter 2 in Original mode. A capture failure and a foreground tab change interrupted the remaining interactive browser checks.

## Chapter 2C: interactive feature lifting

- Added a 0–100% slider, 1.8-second playback using `requestAnimationFrame`, and Reset Lifting. Scrubbing, resetting, or selecting a different feature cancels playback. Changing features starts the new lift at zero.
- Marker centers and surface vertices share `displayedHeight`, which computes `t * g(x1, x2)` while preserving the original horizontal coordinates. The surface reuses its vertex buffer during playback and updates normals and bounds as its heights change. Camera framing uses the full feature extent so scrubbing preserves the orbit view.
- Both plots select observations by their original ID and highlight the same point with its class color and a dark outline. The coordinate panel reports the full feature value separately from the current height. The 3D click handler ignores drags.
- All 22 tests passed, including progress endpoints and midpoint, surface interpolation, and selected-point identity across transformations. The production build passed with the existing bundle-size warning.
- Safari verified 2D selection and its persistence when switching to the radial feature. Playback entered its playing state, but progress stayed at zero in the automation session. Chrome capture failed and Safari pointer input was unavailable for subsequent checks, so playback, scrubbing, and 3D picking were not verified end to end.

## Chapter 3A: horizontal separating plane

- Added Chapter 3 to the existing navigation, with Continue from Chapter 2 and Back to Chapter 2. The chapter reuses the original observations, 2D plot, 3D scatter plot, and fully lifted radial surface.
- Added a translucent purple plane parallel to the mathematical x1-x2 plane. Its position uses the shared world mapping, so mathematical height `c` is Three.js world Y. The plane renders after the feature surface and before the point markers, with depth writes disabled and polygon offset for its overlap with the grid at zero.
- The slider covers `c = 0` to `c = 7` and starts at `0.40`. The classifier scores each fully lifted observation with `z - c`, breaks ties in favor of Class 1, and reports the count and percentage from the original labels. The score, sign rule, and summary are reusable independently of the camera.
- All 26 tests passed. The new tests cover radial heights, threshold and tie behavior, counts at both slider limits, perfect accuracy in the class gap, and coordinate mapping independent of view rotation. The production build passed with the existing bundle-size warning.
- In Safari, moving the slider from `0.40` to `1.97` visibly raised the plane and changed accuracy from 88/100 to 100/100. Verified both the Back and Continue transitions.

## Chapter 3B: synchronized decision boundaries

- The plane height drives the classifier, the 3D intersection, the projected 2D boundary, and the live equations. For positive height, the shared radius is `sqrt(c)`. At zero the views show the origin, and below zero the chapter explains why there is no real intersection. The slider extends to `-0.50` so readers can explore that case.
- The 3D curve uses 128 angular segments at the exact feature height, with the final vertex repeating the first to close the curve. It uses the shared world-coordinate conversion and draws between the translucent plane and the point markers.
- The SVG circle uses the same conversion and scale as the observations, preserves its aspect ratio, and is clipped to the plotting rectangle. Its outline is drawn behind the points.
- All 35 tests passed, including positive, zero, and negative heights, both 3D equations, projection into SVG coordinates, and the inside/on/outside classification rule. The production build passed with the existing bundle-size warning.
- Safari displayed the 2D boundary and the live radius at the initial height. Browser pointer input failed during the slider check, so the synchronized change was not verified end to end in Safari.

## Chapter 3C: water-level analogy

- Added a Chapter 3 view switcher. Both views share one height value and a single radial intersection result, so the selected height carries between views.
- The analogy reuses the radial feature mesh, intersection rim, and original SVG projection. A translucent blue disk sits at world Y = c and uses the same radius and segment count as the rim. At zero the shared intersection is a point, and below zero the display explains the absence of a real intersection.
- Added Perspective, Top View, and Side View pose presets for the analogy, using an orthographic camera so the top projection uses equal scale. The same OrbitControls handle manual rotation and zoom, and Reset Camera restores the last preset. Added three guided explanation stages.
- All 38 tests passed. Added tests comparing the disk plane, sampled rim, feature equation, and SVG projection at heights 1 and 4, plus the zero and negative cases. The production build passed with the existing bundle-size warning.
- Safari showed the circular top projection, advanced the guide, and updated the water height from 0.40 to 3.25 with the radius changing to 1.803. Switching back preserved 3.25 and showed 100% accuracy. After the slider adjustment the Safari automation capture retained the previous 3D frame, so the moved water disk and Side View were not confirmed visually in that run.

## Chapter 4A: the tilt challenge

- Added Chapter 4 navigation, a Continue control in Chapter 3, and Exercise 1. The shifted dataset translates all existing observations by (1.0, 0.7), preserving IDs, labels, and relative positions. The 2D and 3D plots use a square domain from −4 to 4 on each input axis.
- The exercise begins with the height slider. Try Tilting the Plane unlocks the two slope sliders. One set of coefficients drives the live score, accuracy, equations, plane, and both boundaries.
- The 3D plane evaluates `z = a*x1 + b*x2 + c` at its four corners and updates a reusable vertex buffer. The projected circle uses center `(a/2, b/2)` and squared radius `c + (a² + b²)/4`. The sampled rim reuses the radial intersection sampler and places each shifted vertex at its exact plane height. The existing SVG conversion, plot clipping, and classifier summary are shared.
- All 45 tests passed. Tests cover the translation, absence of a perfect horizontal threshold, projection and plane equations, degenerate intersections, signed classification, and a reference configuration that correctly classifies all 100 observations. The production build passed with the existing bundle-size warning.
- Safari verified Chapter 3's Continue control, the height-only initial state, and the tilt-control unlock. Subsequent pointer input failed, so slider-driven motion in the browser was not verified end to end.

## Chapter 4B: XOR challenge

- Added Exercise 2 alongside the Tilt Challenge. The seeded dataset reflects 20 sampled magnitude pairs across all four quadrants, yielding 80 observations with 40 per class. Every point has both coordinate magnitudes between 0.7 and 2.2, and its label follows the sign of the product.
- The exercise reuses the feature registry, SVG and 3D plots, sampled feature surface, horizontal plane, and classification summary. Each transformation starts at `c = 0` and has slider limits that extend beyond its observed heights. The comparison uses `g(x1, x2) - c`, with ties assigned to Class 1. Intersection curves are omitted because the three features produce different intersection geometries.
- Check My Solution gives success or retry feedback and unlocks the explanation. The explanation uses an exhaustive search over gaps between distinct heights and thresholds outside the observed range. On the generated dataset, Linear peaks at 75%, Radial quadratic at 50%, and Interaction at zero gives 80/80.
- All 51 tests and the production build passed. Vite reported the existing bundle-size warning. Safari verified exercise navigation, retry feedback, the unlocked explanation, and the 80/80 success state. Pointer input failed during the off-zero slider check.

## Chapter 5A: intertwined spirals

- Added Chapter 5 navigation and the spiral challenge. The dataset has 72 observations per arm at angles `t = iπ/16` for `i = 0…71`. The radius is `0.35 + 0.175t`, and the second arm is offset by π. Both arms wind more than twice, fit inside the existing plot domain, and use no random perturbation.
- Extracted the shared horizontal-feature challenge from XOR so both chapters use the same transformation selector, sampled surface, adjustable plane, and live score. Chapter 5 adds Reset and keeps solution feedback focused on the current attempt.
- Validation confirmed unique IDs, equal class counts, increasing radial distance, and a minimum cross-arm sample distance above 0.4 units. Two chords from opposite classes cross in their interiors, proving that the original 2D class hulls intersect. Exhaustive tests checked every distinct threshold partition for all three transformed features and found no perfect horizontal classifier.
- All 57 tests passed, and the production build passed with the existing bundle-size warning. Safari showed both plots and verified feature selection, a plane-height change, retry feedback, and Reset. The Interaction score stayed at 50% after the height change because each antipodal pair has equal interaction height and opposite labels.

## Chapter 5B: general-plane feasibility and conclusion

- The offline audit uses the original 144 observations and three height functions imported directly from the app by the TypeScript exporter. The result artifact records a SHA-256 digest of that export, including IDs, coordinates, labels, and computed heights. No Python copy of the generator is maintained.
- SciPy 1.17.1 calls HiGHS through `linprog(method="highs")`. It appends a column of ones for the intercept, converts the labels with `y = 2 * label - 1`, and solves `-y_i [x1_i, x2_i, g_i, 1] · [w1, w2, w3, b] <= -1` with all coefficients unbounded. For the original 2D audit, the third feature column is omitted. Inconclusive statuses are distinct from infeasibility.
- Equivalently, let `f(x) = wᵀφ(x) + b`, where `φ(x) = (x₁, x₂, g(x₁, x₂))`. For each observation, require `yᵢ f(xᵢ) ≥ 1`. A strict separator for a finite dataset has a positive minimum signed margin; dividing its weights and intercept by that margin gives a unit-margin solution. Every unit-margin solution strictly separates the observations. The solver tests whether such coefficients exist.
- The solver used primal and dual feasibility tolerances of `1e-9`. Each feasible candidate was reevaluated against the signed constraints with verification tolerance `1e-8`. The 2D separable and interaction-lifted XOR controls were feasible with minimum margin 1. Original XOR and the original spirals were infeasible. All three lifted spiral mappings returned SciPy status 2, infeasible.
- Chapter 5 renders the saved result table and adds concise sections on selecting expressive features, overfitting, and the explainer’s main takeaway. The website remains static.
- The default shell Python lacked SciPy, so the audit used the installed Anaconda interpreter. The TypeScript build initially lacked Node declarations for the test's crypto import. The digest test now uses Web Crypto without adding a dependency. An identical rerun generated a byte-for-byte matching artifact.
- All 61 tests passed. The production build passed with the existing bundle-size warning. Safari confirmed the table, Chapter 5 feature selection, plane slider, attempt feedback, and navigation to Chapters 1–4.

To regenerate from the project root, use Node 22.18 or later and a Python environment with NumPy and SciPy installed. The checked-in artifact was generated with Node 25.6.1 and SciPy 1.17.1.

```sh
set -o pipefail
node scripts/export_spiral_audit.ts | python scripts/audit_spiral_feasibility.py src/data/spiral_feasibility_results.json
```

## Continuous story refactor, Pass A

- App now renders the five chapter sections in order with stable anchors and visible narrative handoffs. Sticky chapter links use native scrolling with a header offset and reduced-motion support. An IntersectionObserver tracks the chapter at the reading line below the sticky bar and is disconnected on cleanup.
- Chapter 3 presents the classifier and its equations before the water-level activity. Both visible sliders reuse the existing Chapter 3 height state. Chapter 4 presents the tilt and XOR exercises consecutively, with each exercise retaining its local state.
- The page contains six 3D scenes. Plot containers reserve their space, while WebGL canvases mount near the viewport and unmount farther away. The demand frame loop remains in use. Camera position and zoom are saved for a return to the same framing and preset.
- Safari verified the document order, the Chapter 3 and Chapter 5 anchor destinations and active markers, and the shared Chapter 3 height control. The 3D area appeared blank in the Safari automation capture both before and after viewport-based mounting, and Chrome capture did not produce a usable preview. Visual WebGL behavior and narrow-screen layout were not fully verified.
- All 61 tests passed and the production build passed with the existing bundle-size warning.

## Continuous story refactor, Pass B

- Added a session-scoped progression reducer. Chapter 1 starts unlocked. Moving a boundary control enables the explanation, and the explicit Continue unlocks Chapters 2–4. Chapters 2 and 3 remain free to explore without checkpoints.
- An explicit XOR feature selection followed by Check My Solution enables Continue to Limitations. In Chapter 5, selecting a feature or adjusting the plane and then checking the solution enables See What We Learned. The feasibility audit is visible before the conclusion unlocks.
- Locked markers have no navigation target, and locked chapter sections stay unmounted. Explicit Continue and conclusion actions focus and scroll to the destination after React renders it. The existing reduced-motion rule governs scrolling. Unlocks are monotonic during the page session, and earlier activities stay mounted.
- All 67 tests passed, including six new progression and rendering tests. The production build passed with the existing bundle-size warning. Safari verified the three checkpoints, progressing with an imperfect XOR score, seeing the audit before the conclusion, and returning to the original Chapter 1 settings with all unlocks intact. One Safari capture failed after the first Continue click, and a subsequent accessibility read confirmed the expected unlock.

## Continuous story refactor, Pass C

- Confirmed Chapters 1–3 and the water analogy import the same module-level concentric dataset. Chapter 1 owns its line settings. Chapter 2 owns its feature selection, lifting progress, playback, and point selection. Chapter 3 explicitly introduces the radial quadratic feature on the same observations and owns the height shared by both of its demonstrations.
- The tilt exercise owns its plane coefficients. XOR and the spiral challenge each own their dataset, feature, plane height, and feedback. Switching features in either challenge now preserves the height, using a single slider range per dataset that covers all three features. The 3D framing includes that range so sliding the plane does not reframe the camera.
- App continues to own progression and active navigation. Unlocked sections stay mounted. Only offscreen WebGL canvases are suspended, with the existing per-plot camera snapshots retained for matching framing and presets.
- Safari confirmed the Chapter 2 transformation and selected point survived navigation, both Chapter 3 sliders reported the same changed height, and changing the XOR mapping preserved its nonzero height while the spiral and Chapter 3 settings stayed independent. Safari exposed the unlocked tilt controls but did not register a nonzero tilt adjustment in this check. All 67 tests passed and the production build passed with the existing bundle-size warning.

## Dark editorial redesign, Phase 1

- Began on a clean `design/editorial-dark` branch. Updated `src/styles/global.css` with navy page and raised surfaces, high-contrast text, shared control states, a restrained sticky progress bar, and equation/table styling. Typography uses Georgia headings, system sans-serif for text and controls, and system monospace for plot labels.
- Centralized visualization colors in `src/components/classColors.ts` and exposed shared colors to CSS through `App.tsx`. Both plots use lighter blue for Class 0, orange for Class 1, and lavender for boundaries. Updated the 2D grid and selection outline, the 3D canvas background and axes, and existing surface, plane, and water materials. The shared challenge uses a teal success message with the existing text feedback.
- All 67 tests passed, the production build passed with the existing bundle-size warning, and the diff whitespace check passed. Safari screenshots confirmed the theme, navigation contrast, and 2D plot styling in Chapters 1 and 2. Safari showed the 3D background and axis labels with no visible scene geometry in the capture, consistent with prior automation captures. Full 3D contrast, Chapters 3–5 visually, and narrow-screen rendering were not verified in this browser check.

## Light editorial redesign

- Updated the prior uncommitted design work on `design/editorial-dark`. The light theme changes `src/styles/global.css` and the shared SVG and WebGL palette in `src/components/classColors.ts`.
- Used warm paper (#FAF9F6), white plots, pale blue-gray control surfaces, slate text, and soft dividers. The shared plot colors use blue (#397AB9), orange (#C47740), and purple (#8258AC), with contrast ratios of 4.51:1, 3.47:1, and 5.33:1 against white. Main and secondary text achieve 13.94:1 and 5.99:1 against the page background.
- Retained Georgia, system sans-serif, and monospace plot labels. Increased the desktop maximum width to 1440px and used a 5:3 plot-to-controls split in Chapter 1. Linked plots remain two-column on wide screens and stack below 700px. Replaced the fieldset boxes with simple dividers.
- All 67 tests and the production build passed, with the existing bundle-size warning. Safari screenshots confirmed the light presentation in all five chapters and the compact navigation and single-column Chapter 1 layout at increased browser zoom. Safari verified the Chapter 1 and XOR progression controls. The 3D areas remained blank in those captures, so visual contrast of rendered WebGL geometry was not verified.

## Chapter 1 storytelling redesign

- Added an editorial opening, a Begin Exploring anchor, and a larger challenge plot with both sliders and Reset immediately below it. The instructions and live score sit alongside the plot on desktop, and the layout stacks on narrow screens.
- A slider change enables Continue Exploring. That action reveals the discovery and requests a post-render focus and scroll. Let's Add Another Dimension separately unlocks Chapter 2 and continues the story. Chapter 1 keeps its existing dataset, classifier, boundary values, and session progression.
- The discovery starts at partial opacity and uses a short entrance transition, which is skipped for reduced motion. Safari initially captured an empty discovery area when the entrance started at zero opacity, so the starting opacity was raised to keep the content visible.
- Safari verified the opening anchor, both line sliders, a score change from 50% to 55%, the discovery reveal, the Chapter 2 unlock, and returning to the adjusted Chapter 1 rotation. All 68 tests passed, the production build passed with the existing bundle-size warning, and the diff whitespace check passed.

## Chapter 1 layout and navigation refinement

- Removed the five-chapter bar and its scroll observer. Narrative actions still unlock and scroll to the same destinations. Begin Exploring now targets the entire challenge workspace, with a smaller scroll offset because there is no sticky bar.
- Aligned the Chapter 1 label with the top of the plotting area, used a 60/40 desktop grid, and bounded the SVG size relative to viewport height. The square viewBox and coordinate mapping are unchanged. The two numerical sliders and Reset remain in one strip under the plot. The workspace stacks at narrow widths.
- All 68 tests passed, the production build passed with the existing bundle-size warning, and the diff whitespace check passed. Safari confirmed the bar was gone, the plot and controls fit together in the desktop capture, the narrow layout stacked, and rotation and Reset changed the control values. Safari pointer automation failed when trying to set a nonzero position, so a live accuracy change was not reproduced in this pass.

## Chapter 1 natural scroll flow

- Removed the Chapter 1 reveal and Continue actions. The line explanation and new feature question now follow the challenge in the initial document, with no reveal animation or scroll triggered by a slider.
- Chapters 1–4 are available from the start because the former Chapter 1 checkpoint unlocked Chapters 2–4 together. The existing XOR checkpoint still unlocks Chapter 5, and the spiral checkpoint still controls the conclusion.
- Updated progression tests to verify the order of the hero, challenge, explanation, transition, and Chapter 2 in initial markup. All 67 tests passed, the production build passed with the existing bundle-size warning, and the diff check passed.
- Safari confirmed normal scrolling from the untouched challenge through the explanation into Chapter 2. Returning to the challenge and moving the rotation slider still worked.

## Chapter 2 conceptual introduction

- Added a short bridge ahead of the interactive plots. The scalar example distinguishes the original value from its square, and the coordinate example uses the existing radial transformation to compute the lifted representation of (1, 2).
- The diagram uses HTML labels and a decorative SVG arrow, with a stacked layout below 560px. It introduces the mapping before learners see the 3D activity. No new WebGL scene or dependencies were added.
- Safari confirmed the example values, desktop diagram, and ordering before the plots. Selecting Radial quadratic and scrubbing to 50% still worked. The stacked diagram and full 3D playback were not visually verified. All 67 tests passed, the production build passed with the existing bundle-size warning, and the diff check passed.

## Chapter 3 narrative restructuring

- Reordered the chapter into four continuous scenes: the interactive classifier, the plane–surface intersection, the water analogy, and the linear decision rule. Removed the duplicated intersection panel and replaced the water analogy's Previous and Next steps with three short passages.
- The water passage now introduces the square-root relationship with heights 1 and 4, reports the live radius, and explains the zero and negative cases. The general weighted decision function appears after the geometry and begins with the above-or-below classification rule.
- The plane and water sliders still update the same Chapter 3 height. Safari confirmed the scene order and that changing the water height from 0.40 to 3.25 updated both sliders and the radius to 1.803. The Top View button accepted input, but the WebGL geometry was not visible in the capture, so its camera orientation was not visually verified.
- All 67 tests passed, the production build passed with the existing bundle-size warning, and the diff check passed.

## Chapter 3 visualization refinement

- Aligned the classifier plot headings and kept both square plots side by side on desktop. The water analogy now has one larger 3D bowl with camera controls underneath and the water slider and live radius beside it. The classifier's existing 2D boundary remains the projection reference. Both layouts stack on narrow screens.
- Chapter 3 uses a higher oblique camera angle. The water presets stay orthographic, with separate framing extents for the overhead, side, and oblique views. All three axes retain equal units. The feature mesh still uses the existing square sampling domain, so its outer corners extend above the sides.
- Increased the Chapter 3 bowl opacity and rim width and made the blue water disk more distinct. The shared height and mathematical intersection calculations are unchanged.
- Safari displayed the bowl, blue disk, purple rim, and the matching radius of 1.803 at height 3.25. The Side View control accepted input, but the subsequent frame still showed the oblique pose, so the complete preset sequence and mobile layout were not visually verified. All 67 tests passed, the production build passed with the existing bundle-size warning, and the diff check passed.

## Tilt Challenge layout refinement

- Bounded the workspace width relative to viewport height so the two square plots and parameter controls can fit together on desktop. The plot headings align, and the plots stack on narrow screens. The existing square coordinate scale and camera settings are unchanged.
- Placed the height slider and tilt unlock directly under the plots. After unlocking, the same strip holds the three labeled sliders. Accuracy and circle geometry appear together before the explanation. Reset Camera remains with the 3D view.
- Safari confirmed the height-only stage, the unlock action, the aligned horizontal slider strip, and the visible 2D boundary and 3D scene. Coordinate pointer input failed during the nonzero tilt check, so slider-driven changes and camera rotation were not visually reverified.
- All 67 tests passed, the production build passed with the existing bundle-size warning, and the diff check passed.

## Tilt Challenge 3D framing

- The old camera fit a sphere around the full height range from −19.8 to 32, including the lowest possible plane corner and the highest corners of the square surface. That framing left the observations and intersection small.
- Added an opt-in, closer orthographic view for the Tilt Challenge. Its framing uses fixed bounds across the sliders, so changing plane coefficients does not reposition the camera. Other plots retain their existing camera options.
- Sampled the same paraboloid over a circular display domain whose radius covers all observations and every supported intersection, with 0.1 units of clearance. The plane material clips only below z = −3.1, beneath the minimum intercept and every real intersection. Increased marker size and intersection stroke and reduced plane opacity. The canvas, controls, units, and classification equations are unchanged.
- All 67 tests passed, the production build passed with the existing bundle-size warning, and the diff check passed. Safari showed the rounded upper part of the new bowl. The later capture was blank after Reset Camera, so the whole scene and orbit, zoom, and reset behavior were not visually verified end to end.

## Tilt Challenge scoped toolbar

- Moved the existing parameter sliders, stage unlock, and accuracy into one compact toolbar below the plots. Stage 1 and Stage 2 use the same desktop grid, and the graphs, camera controls, and plane state remain in place.
- The toolbar can stick near the bottom only when a measured clearance below the plots and camera controls is available. A ResizeObserver measures the toolbar and an IntersectionObserver checks its clearance. When the plots fill the available view, the controls stay in flow so the toolbar cannot cover geometry. On narrow or short screens the toolbar stays in flow, and the sticky region ends before the explanatory text and XOR.
- Safari verified the height-only stage, the three-slider strip after unlock, and that the toolbar was absent over the XOR activity. Continuous docking, slider-driven WebGL motion, and small-screen behavior were not visually verified. All 67 tests passed, the production build passed with the existing bundle-size warning, and the diff check passed.

## XOR narrative flow

- Removed the XOR check, explanation reveal, and Chapter 5 Continue actions. The XOR explanation now follows the live score, and Chapter 5 follows the existing handoff in the initial document. Feature selection and the height slider preserve their existing behavior.
- Removed the obsolete XOR progression state. The shared challenge still provides Check My Solution and Reset for the spiral exercise, and its final conclusion checkpoint is unchanged. Chapter 4A's workspace and state were left intact.
- Safari verified that switching to Interaction at c = 0 updated the score to 80/80 immediately, that the explanation and Chapter 5 were reachable by ordinary scrolling, and that returning to XOR preserved the selected feature and score.
- All 67 tests passed, the production build passed with the existing bundle-size warning, and the diff check passed.

## Introduction and Chapter 2 selector refinement

- The opening now defines the explainer's linear-classifier scope and introduces the blue center cluster and orange ring as the same observations used in Chapters 1–3.
- Chapter 2 connects the derived-feature examples to choosing a feature that helps distinguish classes. Its selector and current equation now appear before the plots. The default Original option explicitly states that all points lie at z = 0. Progress and playback remain below the plots.
- Added a markup regression test for selector order and the default selection. All 68 tests passed, the production build passed with the existing bundle-size warning, and the diff check passed.
- Safari confirmed the copy, control order, and selection of all three transformed features. Play entered its playing state, but progress stayed at zero in the captured frame. The browser session did not confirm nonzero scrubbing or completed playback.

## Chapter 3 classifier visibility

- The classifier camera previously fit the full square paraboloid up to z = 18, well above the observations. The classifier now samples the same feature over a radius-3 disk and uses a lower, closer perspective angle. The disk covers every observation and all supported real intersections, with equal axis units. The water analogy retains its original surface and camera.
- Made the surface more transparent, enlarged the observation markers, and strengthened the purple plane perimeter and intersection stroke. The surface and plane do not write depth, and markers still depth-test against each other. The new visual settings are opt-in.
- A numerical camera projection check kept the observation centers, plane corners, bowl rim, and applicable intersection samples inside the default frame at heights −0.50, 3.25, and 7.00. The corresponding scores were 60/100, 100/100, and 40/100. Safari confirmed 100/100 at 3.25 and the linked 2D circle, but its capture did not show the 3D scene and pointer automation failed on the subsequent slider checks.
- All 68 tests passed, the production build passed with the existing bundle-size warning, and the diff check passed.

## Chapter 3 illustrated explanations

- Replaced the separate WebGL water workspace with a compact SVG interlude. The bowl profile follows the radial quadratic equation, and its perspective-style water ellipse uses the shared intersection radius. The water slider starts at zero while the classifier retains its negative range. A negative classifier height shows an empty bowl and a no-intersection message.
- Added a compact 2D/3D comparison using the existing scatter plot and an SVG projection of the same lifted observations and plane. Both illustrations follow the existing shared height. The threshold intuition now precedes the weighted decision equation. The main classifier scene was left in place.
- Safari displayed the bowl and confirmed changing water height from 3.25 to 3.50 updated both sliders and the radius to 1.871. The accessibility tree confirmed the two comparison headings precede the formal equation. All 68 tests passed, the production build passed with the existing bundle-size warning, and the diff check passed.

## Tilt Challenge controls available immediately

- Removed the tilt unlock and stage labels. The opening now explains why changing height changes the radius, while tilting shifts the center. The plane still starts at a = 0, b = 0, c = 1.
- Enlarged the live accuracy percentage in the existing toolbar and retained the correct count and circle readouts. The plots, camera, equations, docking behavior, and XOR exercise are unchanged.
- Safari confirmed all three sliders are present initially with the horizontal plane and a score of 66/100. This browser check did not exercise nonzero slider changes. All 68 tests passed, the production build passed with the existing bundle-size warning, and the diff check passed.

## Chapter 5 investigation and conclusion

- Reframed the spirals as an investigation. Removed Check My Solution, attempt feedback, and the final reveal action. The three mappings, plane slider, live score, camera controls, and Reset remain available.
- Separated the horizontal-plane explanation from the saved general-plane results. The table still reads the original audit artifact, and the unit-margin formulation now appears in a secondary technical note. The feature-expressivity discussion and five-point recap are visible in the initial document.
- Replaced tests for the retired checkpoints with a document-order regression check. All 66 tests passed, the production build passed with the existing bundle-size warning, and the diff check passed.
- Safari confirmed all three feature choices, a live score change from 65/144 to 68/144 when moving the Linear plane from c = 0 to c = 2, and Reset returning to zero. The browser accessibility tree showed all three infeasible rows and the conclusion without a reveal action.

## Chapters 2 and 3 live-update visibility

- Grouped the Chapter 2 selector, playback strip, and plots into one workspace. The selector remains before the plots. The slider and Play/Reset share a compact strip that stays at the top of the workspace while scrolling on viewports with sufficient height. An initial Safari check showed that sticking the full selector and playback block obscured too much of the plots, so only playback sticks.
- Made the Chapter 3 comparison wider and placed the existing bowl and water slider in a sticky desktop column alongside it. On narrow screens the layout stacks and only the existing slider can stick. The same height still drives the bowl, comparison, and main classifier.
- Safari showed both Chapter 2 plots with the compact strip at 50% lifting, and later showed the enlarged Chapter 3 comparison alongside the bowl and water slider. Play entered its playing state but Safari automation did not observe progress beyond 0%. The mobile sticky behavior was not visually verified.
- All 66 tests passed, the production build passed with the existing bundle-size warning, and the diff check passed.

## XOR camera framing

- Added an XOR-only perspective default and reset view at a shallow angle so the purple plane has a visible face and the interaction feature's positive and negative heights read vertically. The camera fits the observations, axes, and full selectable plane-height range without fitting the outer edges of the theoretical surface. Linear, Interaction, and Radial quadratic share this framing, so switching features preserves the camera pose.
- Reduced XOR surface opacity, highlighted the existing purple plane perimeter, and enlarged its observation markers. Surface geometry and depth testing are unchanged. The shared camera settings for the other exercises are unchanged.
- A numerical projection check kept all 80 observations in frame for all three mappings, along with the axis label anchors and plane corners at c = −6, 0, and 10. With Interaction and c = 0, all orange marker centers projected above the plane center and all blue marker centers below it. Safari confirmed 80/80 at c = 0 and showed the outlined plane and faint saddle after Reset Camera. The browser capture clipped the upper portion of the plot, and browser automation lost access to the window before manual drag and zoom could be verified.
- All 66 tests passed. The production build passed with the existing chunk-size warning. The diff check passed.

## Chapter 5 results and conclusion

- Combined the horizontal-plane explanation and tilted-plane audit under “Why Couldn't We Reach 100%?” The table translates all three saved infeasible outcomes into plain language. The optional “How we checked” disclosure explains strict separation and the unit-margin constraint.
- Added a short transition from expressive features to generalization, then connected the feature-lifting conclusion to the concentric circles, XOR, and spirals. The results and conclusion are present in the initial document.
- The first test run surfaced a display assertion expecting “Infeasible.” Updated the display and story-order assertions while retaining the audit's input digest and solver status checks. All 66 tests passed on rerun. The production build passed with the existing chunk-size warning, and the diff check passed.

## Classroom presentation visualization fixes

- XOR and spirals previously supplied observations to the original-space plot without boundary geometry. Their shared challenge now projects the zero set of the active score, g(x₁, x₂) − c, into the plot domain. Linear produces a clipped line, Interaction produces separate sampled branches or the two axes at zero, and Radial quadratic reuses the existing circle radius. Empty intersections are omitted and isolated intersections can display as points.
- Chapter 3's classifier, Chapter 4's Tilt and XOR challenges, and Chapter 5's spirals now put their existing controls before their plots in scoped workspaces. A responsive top-sticky strip follows Chapter 2's playback pattern. The water analogy retains its shared height and existing docking behavior.
- Added tests that check boundary vertices against the actual classifier score at multiple heights, including vertical and disconnected branches, corner touches, and empty intersections. All 71 tests passed. The production build passed TypeScript checking and emitted the existing chunk-size warning. The diff check passed.
- Chrome accessibility checks showed both projected boundaries, all three active feature choices in each challenge, live height and accuracy changes, the synchronized Chapter 3 water and classifier heights, and a nonzero tilt value. Browser captures did not show the target workspaces and the window became unavailable during scrolling. Camera motion, lifting playback completion, responsive layout, sticky entry and exit, browser console, and the full reset and point-selection flows were not verified in the browser.

## Project-wide mathematical typesetting

- Added a shared memoized KaTeX component and used it for inline and display equations, graph axis symbols, transformation options, audit formulas, and live plane, tilt, radius, and coordinate readouts. Kept the underlying arithmetic, numeric precision, and existing accent colors. Long display equations scroll within their own block on narrow screens.
- All 71 tests and the production TypeScript/Vite build passed. Checked that the built stylesheet references bundled KaTeX fonts with relative paths that resolve under a repository subpath. The build retains its chunk-size warning.
- Chrome's production preview showed the equation markup and accepted a rotation change, feature selections, a synchronized water and plane-height change, and a negative tilt. Responsive overflow and rendering performance were not measured. The dependency audit also reported an existing transitive cross-spawn advisory unrelated to KaTeX.

## Offline polynomial spiral experiment

- Added a reproducible Python/scikit-learn experiment under `scripts/spiral_experiment/`. It retains Chapter 5's two-arm geometry and generates 300 balanced observations with independent Gaussian coordinate noise (σ = 0.10, seed 375). It uses a stratified 210/90 main split (seed 42) and three fixed robustness splits (43, 44, 45).
- Verified every monomial basis from degree 1 through 15, trained the same train-only scaling and L2 logistic regression pipeline on each split, and exported membership, predictions, correctness, metrics, and main-split zero contours to `src/data/spiral_polynomial_experiment.json`. The contour grid is 513 × 513. Refined exported vertices had a maximum absolute decision score of 6.77 × 10⁻⁸ after rounding. The maximum segment-midpoint score was 0.00165.
- Main-split training accuracy grew from 55.7% at degree 1 to 73.8% at degree 15, with small dips and plateaus along the way. Test accuracy reached 67.8% at degree 9 and held through degree 15. The final gap was 6.0 percentage points, but the largest gap (12.5 points) occurred at degree 4. All splits ended above their degree-1 test accuracy. The extra splits plateaued or dipped slightly after their peaks, with degree-15 gaps ranging from −2.9 to +11.3 points. These settings gave no consistent high-degree decline in held-out accuracy.
- All 60 fits converged with zero captured warnings and at most 93 iterations. A second run reproduced the JSON byte for byte. Independently checked the main-split counts, per-point correctness, and reported accuracies. The existing 71 tests passed, and the production build passed with its existing chunk-size warning.

## Chapter 6 interactive polynomial investigation

- Added “Is More Always Better?” after the spiral limitations discussion and moved the existing overall conclusion below the new chapter without changing its wording. The demo uses one square scatter plot with the fixed export bounds and Chapter 2's scoped sticky-control pattern on desktop.
- The degree slider selects the matching stored model and its separate contour paths. The plot starts with 210 training observations. Revealing the 90 held-out observations adds hollow markers, crosses for saved misclassifications, test accuracy, and the signed gap in percentage points. Reset restores degree 1 and hides the holdout. The feature mapping and dimensionality use the shared KaTeX renderer.
- Tests checked all 15 rendered contour sets, metric values, and misclassification marker positions against the export. All 87 tests passed. The export remains byte-identical to the reproduced offline artifact. The production build passed TypeScript checking and retained the chunk-size warning.
- Safari showed the plot and held-out marker styles, confirmed the reveal metrics at degree 1, changed the slider to degree 8 (44 features, 68.1% training accuracy), and reset to degree 1 with the holdout hidden. Narrow-screen browser layout and a full console sweep were not verified.

## Offline spiral-aware feature comparison

- Added `run_spiral_aware.py` and a separate `spiral_aware_experiment.json`. The experiment reads the existing 300 polynomial observations and uses the same four split seeds. It fits a doubled-angle phase alignment on each training subset, with a fixed origin and a continuous cosine feature inside the radius-0.05 disk. Scaling and L2 logistic regression retain the polynomial protocol.
- On seed 42, the three-feature model estimated k = 5.648354 and φ₀ = 1.201024 radians and achieved 99.0% training and 97.8% test accuracy. The best observed polynomial test accuracy was 67.8%, a 30.0-point difference. On seeds 43–45 the spiral-aware model scored 98.9% on each holdout, versus retrospective polynomial peaks of 63.3%, 74.4%, and 65.6%. The four splits share the same noisy sample.
- All four fits converged in 12 iterations without warnings. Independent checks reproduced exported features, predictions, and all metrics from the unscaled plane, and changing held-out coordinates and labels left every fitted parameter identical. The largest absolute contour-vertex score was 4.59 × 10⁻⁸. The new export reproduced byte for byte, and the polynomial export retained its original SHA-256. All 87 existing tests and the production build passed with the existing chunk-size warning.

## Chapter 6 spiral-aware visualization

- Added Polynomial and Spiral-aware modes to the existing workspace. Mode switches preserve the degree and reveal state. Reset restores Polynomial, degree 1, with the holdout hidden. The 2D plot uses the same points, bounds, and split in both modes and draws the selected export's fitted contours.
- Spiral-aware mode pairs the original-space plot with the exported lifted observations and the exact separating plane in unscaled lifted coordinates. Both plots share the held-out visibility and saved misclassification flags. The comparison reads the degree-15 and spiral-aware metrics from their exports. The typeset feature explanation shows the fitted parameters and the radius-0.05 attenuation. The 3D scene starts at the fitted heights so its plane and predictions apply immediately.
- All 90 tests and the TypeScript/Vite build passed. Both data exports matched their reproduced copies byte for byte. Numerical checks reproduced every plane prediction and placed all 300 lifted point centers and the four plane corners within the default camera frame. The build still warns about chunk size.
- Safari confirmed the 2D contours, the 97.8% holdout result and 30.0-point comparison, switching back to degree 8 with the holdout still visible, and the full reset. The 3D controls and axis labels appeared, but Safari's capture did not show the WebGL geometry and the Chrome check timed out. Live camera rotation and narrow-screen layout remain unverified.

## Chapter 6 classroom narrative

- Replaced the end of Chapter 5 with a question about adding more features. Chapter 6 now presents the prediction and fixed experimental setup before the interactive, with a short prompt to compare degrees 4, 9, and 15 using the existing controls.
- Placed the polynomial interpretation after the interactive, followed by the geometry-informed question and a prompt to switch modes. The text uses the saved metrics to describe diminishing returns, the split-specific gap, and the spiral-aware result without treating either as universal. The final takeaway connects representation, nonlinear boundaries, and generalization.
- Checked the story order and that the key test scores are absent before the interactive in the initial markup. Both experiment exports matched their previously reproduced copies byte for byte. All 90 tests passed, and the production build passed TypeScript checking with the existing chunk-size warning.
- A presentation walkthrough on paper allocates 55 seconds to the introduction and Chapter 1, 75 seconds each to Chapters 2 and 3, 95 seconds to Chapter 4, 75 seconds to Chapter 5, 3 minutes to Chapter 6, and 25 seconds to the conclusion (9 minutes 40 seconds total). This assumes one focused demonstration per topic and summarizes the optional solver details. A timed live rehearsal was not performed.

## Polynomial regularization follow-up

- Added `scripts/spiral_experiment/run_regularization.py` and `REGULARIZATION.md` for degrees 1–25 on the original saved observations and four split seeds. All conditions used the original polynomial basis and training-only scaling. Compared L2 at C = 1 and C = 100 with unregularized logistic regression at the original L-BFGS settings.
- Exported all 300 fits, split memberships, metrics, log losses, predictions, convergence diagnostics, and fitted contours in `src/data/spiral_regularization_experiment.json`. The C = 1 arm reproduced the saved degrees 1–15 metrics on all splits and main-split predictions. Both earlier exports retained their previous SHA-256 digests.
- Both L2 arms gave 100 reliable fits each. Of 100 unregularized fits, 32 had numerical overlap certificates. All 68 at degrees 9–25 attained strict training separation and therefore had no finite unregularized maximum-likelihood fit, even though L-BFGS stopped without convergence warnings. The export marks these final iterates as questionable and retains their results. No fit crashed.
- Across degrees 16–25 and all four splits, weak L2 improved both training and held-out accuracy in all 40 paired comparisons. It also increased held-out log loss and contour length in all 40, with larger accuracy gaps in 20. On the main split, weak L2 test accuracy peaked at 78.9% at degree 11 and finished at 75.6%. Its training log loss fell from 0.406 at degree 10 to 0.305 at degree 25 while test log loss rose from 0.552 to 2.543. Degrees 10 to 25 showed the same train/test log-loss divergence on every split. This supports deterioration in probability predictions under weaker regularization, with mixed accuracy-gap trends and no consistent high-degree accuracy collapse.
- The contours for all 300 iterates verified to an absolute vertex score of 10⁻⁵ or better. Nine-decimal rounding initially exceeded tolerance on the 68 strictly separable fits, so vertices with large residuals are locally refined at full float precision. Segment midpoints remain approximations, especially with extreme unregularized scores. Independently checked all exported labels, split membership, correctness, accuracies, and gaps. All 90 web tests and the production build passed with the existing chunk-size warning.
- A second run reproduced the regularization JSON byte for byte (SHA-256 `75979680083ffe667bfd2ccc7e6a7951c358e89dc85f540af251e7e9895c935f`).

## Chapter 6 regularization controls

- Added Original L2 and Weak L2 to the polynomial workspace and extended the degree slider through 25. The live plot uses the selected model’s fitted contours and saved correctness flags. Training log loss is secondary to accuracy, and the reveal control governs both held-out metrics.
- Added `scripts/spiral_experiment/export_regularization_view.py` to extract the 50 verified main-split L2 models from the offline export. The browser artifact keeps their numerical data and skips unregularized models and additional-split contours. Running the extractor with `--check` verifies that the browser copy matches the source.
- The narrative guides a comparison of weak-L2 degrees 10 and 25, explains the log-loss divergence across the four splits, and labels the spiral-aware comparison against the original degree-15 baseline. The spiral-aware 2D and 3D scene code and source data were preserved.
- All 125 tests and the TypeScript/Vite build passed. Tests covered both settings at all 25 degrees, including fitted contours, predictions, hidden and revealed metrics, and the existing spiral-aware plane. Safari confirmed selection of Weak L2, a degree change, reveal, state preservation across modes, and reset to Original L2 at degree 1 with the holdout hidden. A full responsive layout check was not performed. The expanded contour payload increased the production JavaScript bundle to about 1.71 MB gzip, and Vite still flags its chunk size.

## Offline concentric-circle lifting experiment

- Added a separate 300-observation dataset using the explainer's inner disk (maximum radius 0.78) and outer annulus (radii 2.05–2.50), balanced across classes. Fixed Gaussian coordinate noise at σ = 0.45 and generation seed 375 before fitting. Used the same four stratified split seeds and training-only scaling as the spiral experiments.
- Evaluated complete polynomial degrees 1–25 and the three-feature radial baseline under L2 at C = 1 and C = 100. The separate circles export contains all 208 fits, split memberships, predictions, metrics, and fitted zero contours. The spiral exports retained their prior digests.
- On the main split, degree 2 and degree 25 both scored 94.4% with C = 1 and 97.8% with C = 100. Weak-L2 training accuracy rose from 98.1% to 99.0% over that comparison. Accuracy fell by 2.2 points as training accuracy rose on seeds 43 and 44 at C = 1, and on seed 43 at C = 100. The three-feature radial baseline matched or beat degree 25 in seven of eight paired comparisons. Unlike the spiral weak-L2 results, main-split test log loss was nearly flat from degree 2 to 25 under both settings.
- At weak L2, main-split contour length grew from 8.94 at degree 2 to 15.08 at degree 25, with one versus four paths. The main loop grew only to 9.10. The added paths were peripheral, so the added contour length alone does not show that the fitted boundary tracked individual noisy training points.
- All 208 fits converged without warnings. Maximum absolute decision score at any exported contour vertex was below 10⁻⁵. Independently checked split stratification, predictions, correctness, accuracies, gaps, and contour bounds. A second run reproduced the JSON byte for byte.

## Unregularized least squares on the concentric circles

- Reused the previous 300 noisy circle observations and the exact four split memberships. Added an offline SVD experiment for polynomial degrees 1–25 and the three-feature radial quadratic baseline. Standardization uses training data only. The centered slope solve uses a minimum-norm pseudoinverse with a relative cutoff of float64 epsilon × max(n, D), then restores the intercept.
- From degree 10 to 15, training accuracy rose on all splits and held-out accuracy fell on all splits. On seed 42, accuracy moved from 98.6% training and 96.7% held-out to 100.0% training and 70.0% held-out. Both degrees were stable to the tested cutoff changes on every split. Main-split contour length increased from 29.3 to 71.2 and path count from two to eleven. The radial model kept a single contour and had better test accuracy than degree 15 on every split.
- Degree 20 is the first with more features than the 210 training observations (230 features). All fits at degrees 19–25 and the seed-42 fit at degree 18 were rank-sensitive. At degree 25 on seed 42, the default rank was 204, retained condition number about 9.53 × 10¹², and held-out accuracy was 78.9%. The two alternative cutoffs gave 70.0% and 68.9%.
- All 104 fits completed and their contours passed the relative residual and root-bracket checks. Maximum relative vertex residual was 5.71 × 10⁻¹⁶. Absolute residual reached 0.438 in the most ill-conditioned scores, so the export includes both measures. An independent augmented-design solve verified predictions and held-out MSE at degrees 2, 10, and 15 across the four splits. All 125 frontend tests passed.
- A second run reproduced the least-squares JSON byte for byte. The preceding circles and spiral exports retained their prior SHA-256 digests.

## Unregularized least squares on the saved spirals

- Added an offline runner for polynomial degrees 1–15 and the spiral-aware three-feature model. Reused the saved 300 observations and all four split memberships, the circles SVD protocol, and the original training-only spiral phase estimator and attenuation rule. Both prior logistic exports and the circles experiment retained their previous digests.
- From degree 11 to 15, training accuracy rose and held-out accuracy fell on all four splits. On seed 42 it moved from 98.6% training and 92.2% held-out to 99.5% training and 81.1% held-out. The spiral-aware fit achieved 99.0% training and 97.8% held-out on seed 42, and 98.9% held-out on the three additional splits, matching the earlier spiral-aware logistic accuracies and exceeding every least-squares polynomial degree on its corresponding split.
- All 64 fits retained full slope rank and were stable under the tested rank cutoffs. The main degree-15 condition number was about 3.78 × 10⁶, and its large held-out MSE indicates that raw scores can extrapolate poorly even without cutoff sensitivity. All contours passed relative-residual and root-bracket checks. An independent polar lift and augmented solve verified the spiral-aware heights, predictions, held-out MSE, and unscaled plane contours. Both new JSON files reproduced byte for byte, and all 125 existing tests passed.

## Chapter 6 least-squares integration

- Replaced Chapter 6's logistic data and regularization selector with the final least-squares investigation. The dataset selector starts at Concentric circles and switches the same workspace to Spirals. Both polynomial sweeps show degrees 1–15. Spiral-aware mode uses the least-squares contours, predictions, lifted heights, and fitted plane.
- Added a deterministic view extractor for the three source exports. It retains the validated main-split contours and predictions and the split scores needed for the narrative. The interactive reset returns to circles, degree 1, with the holdout hidden. Dataset and transformation changes retain the degree and reveal settings.
- Updated the methodology, guided circles and spiral comparisons, retrospective spiral-aware comparisons, and conclusion. The numerical caveat distinguishes stability under the tested cutoffs from a general guarantee. Earlier experiments and Chapters 1–5 were preserved.
- Tests checked contours, metrics, predicted-class correctness, and both holdout states at all 30 polynomial settings, plus predictions from the least-squares spiral-aware plane. Safari confirmed switching datasets and modes, retaining reveal, displaying 97.8% with the +16.7 and +5.6-point comparisons, and resetting. The full narrow-screen layout and visual WebGL plane were not rechecked. All 105 tests and the production TypeScript/Vite build passed with the existing chunk-size warning.

## Chapter 6 scroll-based investigation

- Replaced the dataset and transformation selectors with three sequential stages. The circles stage places the square plot and its controls on the left, and the spirals stage places them on the right. Both stack in plot-first order on narrow screens. The spiral-aware stage uses the existing paired 2D and 3D views.
- Each polynomial stage owns its degree and held-out visibility. The spiral-aware view has its own held-out visibility. Reset applies to the relevant polynomial stage. Moved methodology into a native disclosure and kept brief interpretations next to their experiments.
- Reused the verified least-squares export and existing visualization components. The 3D view uses viewport activation and demand-based rendering. The export consistency check passed. Safari verified the stage order, independent degree and reveal controls, scoped reset, and 97.8% held-out accuracy for the spiral-aware model.
- All 105 tests passed, and the production build passed TypeScript checking with Vite's chunk-size warning. The narrow-screen layout and the visual alignment of the WebGL plane were not independently confirmed. Scrolling performance was not benchmarked.

## Chapter 6 final refinements

- Named overfitting in the circles interpretation and connected the degree-15 fit (100.0% training, 70.0% held-out) to the more complex boundary. The degree 10–15 accuracy tradeoff occurred on all four splits.
- Tightened the polynomial sections, added slider landmarks without changing integer selection, and reserved rows for held-out accuracy and the generalization gap. The desktop plot width responds to viewport height while the square SVG and equal axis scaling are preserved. Checked in markup and CSS that each polynomial sticky fieldset is bounded by its own plot column, and the spiral-aware reveal is bounded by its stage. The Chapter 6 controls stay in normal flow on narrow screens.
- Added the spiral geometry introduction and moved fitted parameters and origin attenuation into the methodology disclosure. The reveal-only comparison reads the saved 135-dimension (81.1%), 3-dimension (97.8%), and best polynomial degree-11 (92.2%) results directly from the export.
- Safari confirmed the hidden metric rows and revealed comparison. The local Chapter 6 fragment loaded and the existing Begin Exploring link updated the URL to the Chapter 1 challenge fragment. Scrolling itself has no URL update mechanism. All 105 tests and the production build, including TypeScript checking, passed. Vite retained its chunk-size warning. Laptop viewport fit and the sticky release points were checked from the layout rules and were not visually measured across viewport sizes.

## Final mathematical clarity pass

- Chapter 2 now illustrates retaining the input in a one-variable lift. Chapter 3 distinguishes circular, point, and empty intersections, and the Tilt Challenge qualifies its circular-boundary wording.
- Chapter 5 explains strict separation and the solver’s scope in plain language. The formal unit-margin condition and its equivalence to strict separation remain documented in the Chapter 5B entry above.
- Chapter 6 explains the least-squares objective, training-only standardization, split design, and zero-score convention. Both sliders now show a symbolic classifier for the selected degree and identify its zero set. Added an intuitive explanation of the spiral-aware lift and recorded its fitted parameters, origin adjustment, and numerical diagnostic references in the spiral least-squares documentation.
- The first test run caught an assertion that disallowed the word “regularization” even in the requested methodological explanation. Updated the assertion and verified the displayed classifier expressions for both datasets across all degrees. All 105 tests passed, as did TypeScript checking, the production build, and the whitespace check. Vite retained its chunk-size warning.

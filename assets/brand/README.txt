Company logos for Stationkeeper (3.0.3) and Graphics Review (4.195.0). A logo is optional.

Put the company logo here as logo_01.png (and logo_02.png, logo_03.png for teammates, in order), PNG, up to about 600
pixels wide and high. A square logo fills the space at the top of the menu.

4.202.0: a logo can have one file for each look, so a logo with white in it shows in both:
  logo_01_dark.png   the dark look; it sits on the dark menu itself (no white plate)
  logo_01_light.png  the light look; it sits on a white plate
  logo_01.png        both looks, when there is no file for the look in use; it sits on a white plate
Graphics Review is always dark, so it takes logo_01_dark.png when there is one.

The build bundles this folder into the program. An installed copy reads the same names in its program files, in
_internal\assets\brand (Settings > Company logo shows the folder); restart Stationkeeper after placing one. The logo
files stay off GitHub: git ignores them.

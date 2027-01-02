# 0006. Theme button

Status: done

## Problem

The button always showed a moon, and the whole window flipped at once. Later it showed the theme that is on, and people took it for the one it turns on (issue #28).

## Behaviour

- The icon is the theme a press turns on: a moon while it is light, a sun while it is dark. The hint says the same in words.
- The new theme opens as a circle from the button in about half a second. Everything stays usable, and a second press during it works.
- People who asked the system for less motion, and old browsers, get an instant change.

## Not included

A third state for “as in the system”: it is in the settings.

## Criteria

- [x] C1. The icon and the hint name the other theme, also after a restart → by hand: switch, reload, look
- [x] C2. Fast repeated presses end in the right theme without errors → by hand: press five times quickly, look at the console
- [x] C3. With reduced motion there is no animation → by hand: turn it on in the system

## Plan

`static/index.html` has both icons, `static/style.css` turns them, `static/app.js` uses view transitions of the browser.

## Tasks

- [x] T1. Icon and transition (C1, C2, C3)

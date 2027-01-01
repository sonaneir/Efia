# 0006. Theme button

Status: done

## Problem

The button always showed a moon, so it did not say which theme is on, and the whole window flipped at once.

## Behaviour

- A sun in the light theme, a moon in the dark one. Pressing turns one into the other.
- The new theme opens as a circle from the button in about half a second. Everything stays usable, and a second press during it works.
- People who asked the system for less motion, and old browsers, get an instant change.

## Not included

A third state for “as in the system”: it is in the settings.

## Criteria

- [x] C1. The icon matches the theme, also after a restart → by hand: switch, reload, look
- [x] C2. Fast repeated presses end in the right theme without errors → by hand: press five times quickly, look at the console
- [x] C3. With reduced motion there is no animation → by hand: turn it on in the system

## Plan

`static/index.html` has both icons, `static/style.css` turns them, `static/app.js` uses view transitions of the browser.

## Tasks

- [x] T1. Icon and transition (C1, C2, C3)

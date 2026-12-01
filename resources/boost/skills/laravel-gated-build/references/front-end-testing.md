# Front-end testing

Read by the gate writer and the builder for a slice whose layers include `resources/js/**`, before the first front-end test is written or run. The Pest rules of the pack hold for the back end; this page covers the Vitest side.

## Tools

- Component tests are Vitest tests that mount Vue components with `@vue/test-utils` and assert what a user sees and does: rendered text, emitted events, the result of a click or a key press, never a component's private state.
- The Storybook Vitest addon (`@storybook/addon-vitest`) runs every story as a Vitest test in browser mode: each story is a render smoke test, and its play function and `expect` calls are assertions, so a story is also a test.
- The Storybook accessibility addon (`@storybook/addon-a11y`) must report 0 violations in light and in dark on every story: set `parameters.a11y.test` to `'error'` so a violation fails the run (with `'todo'` or `'off'` the run stays green), and run the stories once per theme through the project's own theme toggle (a decorator or a global).
- The front-end gate is `npm run test`, a step of the one gate command (`composer test`), so the Vitest tests run beside Pest, locally and in CI. The project's `test` script is `vitest run`, which never starts watch mode.

## Keyboard table

Each interactive component (a button, a menu, a dialog, a tab list, a combobox) gets its own keyboard table in its test or story file, with one row per key the component handles: the key, where focus is before, what the component does, and where focus is after. Each row becomes one test that presses the key and asserts both the result and the focused element.

| Key | Focus before | Result | Focus after |
|---|---|---|---|
| Escape | a menu item | the menu closes | the trigger button |

A key the component does not handle gets no row; a key that must do nothing (Tab leaving a dialog that traps focus) gets one, with the result "nothing".

## jsdom or browser mode

- Use jsdom (the Vitest `environment`) for logic, props, emitted events and markup that needs no layout: it is fast and runs without a browser.
- Use Vitest browser mode (`test.browser` with the Playwright provider, `@vitest/browser-playwright`) when a test needs real focus, layout, a real keyboard, CSS or colour contrast: jsdom has no layout and only approximates focus, so a keyboard table and the accessibility addon run in browser mode only.
- When both are needed, keep two Vitest projects (`test.projects`), one per environment, so the fast tests stay fast.

## DDEV

Everything runs through DDEV, never on the host: `ddev npm run test` runs the gate, `ddev npm ci` installs the dependencies. Browser mode needs Playwright's Chromium and its system libraries in the web container (the container, not the host, runs the browser). Since Vitest 4.0 the Playwright provider is the separate package `@vitest/browser-playwright`, used in the browser config as `import { playwright } from '@vitest/browser-playwright'`.

```
ddev npm install --save-dev @vitest/browser-playwright playwright
ddev exec npx playwright install --with-deps chromium
```

The second command is a one-off: `--with-deps` also installs the system libraries, and for a non-root user Playwright tries to become root, which works for the DDEV web user (DDEV's own Playwright example runs the same install as that user). `ddev stop` removes the container and `ddev restart` rebuilds the in-container home directory, so what a command installed there at runtime (the browser in `~/.cache`) is not kept; run it again after either, and after a Playwright upgrade.

To keep the browser and the libraries, install them while the image is built, in `.ddev/web-build/Dockerfile.playwright`, with `PLAYWRIGHT_VERSION` set to the Playwright version of `package.json`, then run `ddev restart`:

```
ARG PLAYWRIGHT_VERSION=1.64.1
USER $username
RUN npx --yes "playwright@${PLAYWRIGHT_VERSION}" install --with-deps chromium
USER root
```

The browser runs headless (`browser.headless`), since the container has no display. CI needs the browser too: with `"ci": true` the setup adds `npx playwright install --with-deps chromium` after `npm ci` when `package.json` lists `playwright`, `@playwright/test` or `@vitest/browser-playwright`. Sources: the Playwright browsers page (`https://playwright.dev/docs/browsers#install-system-dependencies`), the DDEV image customization page (`https://docs.ddev.com/en/stable/users/extend/customizing-images/`) and the Vitest browser mode guide (`https://vitest.dev/guide/browser/`).

## Exit rules

A Vitest run that finds no test files (`No test files found`) exits 1: it is a failure, never a pass, and a gate that holds no Vitest test proves nothing. Only a run that prints its `Tests` result line and exits 0 is a pass; no result line is a broken run, never a proof.

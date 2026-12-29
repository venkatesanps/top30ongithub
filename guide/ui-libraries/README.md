# 13 React UI libraries, checked (December 2026)

Built from a post that lists thirteen GitHub repos to "paste into your next prompt" (an
independent creator, read December 29, 2026). Every one is a real, MIT-licensed, maintained
library that does one job well. This page checks each against npm and its own docs, and explains
why a list of links isn't enough for an agent. The [`ui-stack-check`](../../plugins/top30-ui/skills/ui-stack-check/)
skill turns the checks into a script.

**Verdict:** keep the list, change how you use it. Several of these libraries were renamed or
rewritten after most AI models were trained, so an agent given only the links writes code for the
old version. Give it the current package names, versions and traps instead:
`python3 ui_stack.py prompt app/`.

## How to use this

1. Look up the libraries you use in [the table](#the-thirteen).
2. Read [what changed](#what-changed-since-most-models-were-trained): those are the breaks an agent will hit.
3. Run `ui_stack.py check app/` from the [`ui-stack-check`](../../plugins/top30-ui/skills/ui-stack-check/)
   skill, then paste `ui_stack.py prompt app/` into the agent's prompt.
4. Try the [self-checks](#self-check).

## The thirteen

Versions are the latest on npm on December 29, 2026. "shadcn/ui" is the component built on it,
if any.

| Library | Job | Install today | Checked | shadcn/ui | Watch |
|---|---|---|---|---|---|
| cmdk | command menu (Cmd+K) | `cmdk` | 1.1.1 | Command | needs Command.List; values case-sensitive; style with data-selected="true" |
| Embla Carousel | carousel and slider | `embla-carousel-react` | 8.6.0 | Carousel | hook is the default export; autoplay needs a pause control |
| input-otp | one-time code input | `input-otp` | 1.5.0 | Input OTP | keep autocomplete=one-time-code; one real input underneath |
| Base UI | unstyled accessible components (dialog, popover, menu, select, combobox, tabs and more) | `@base-ui/react` | 1.10.0 | default primitives since July 2026 (Radix still supported) | renamed from @base-ui-components/react; import per component |
| NumberFlow | animated number changes | `@number-flow/react` | 0.6.2 | - | before 1.0; leave reduced motion on |
| react-colorful | color picker | `react-colorful` | 5.9.0 | - | pair the picker with a text input |
| react-dropzone | file drag-and-drop upload | `react-dropzone` | 20.2.3 | - | major 20; recheck type and size on the server |
| React DayPicker | calendar and date picker | `@daypicker/react` | 10.0.3 | Calendar and Date Picker | v10 renamed the package and removed v9's deprecated props |
| Floating UI | positioning tooltips, popovers and menus | `@floating-ui/react` | 0.27.20 | - | before 1.0; Base UI already positions its own popups |
| dnd kit | drag and drop, sortable lists | `@dnd-kit/react` | 0.5.4 | - | two APIs: classic @dnd-kit/core or new @dnd-kit/react (0.x) |
| Sonner | toast notifications | `sonner` | 2.0.8 | Sonner | one Toaster at the root; nothing important only in a toast |
| Recharts | charts | `recharts` | 3.11.3 | Chart | v3 removed CategoricalChartState; accessibility layer on by default |
| TanStack Table | headless data tables (sorting, filtering, paging, grouping) | `@tanstack/react-table` | 9.3.8 | Data Table | v9 replaced useReactTable with useTable; ships agent skills |

## What changed since most models were trained

| Library | What an agent will likely write | What's current | Source |
|---|---|---|---|
| Base UI | `@base-ui-components/react` | the package was renamed `@base-ui/react`; the old name is deprecated on npm | npm deprecation notice (`npm view @base-ui-components/react deprecated`) |
| TanStack Table | `useReactTable`, `getCoreRowModel` from `@tanstack/react-table` | v9 exports `useTable`, `tableFeatures` and `create*RowModel`; the v8 names live only in `@tanstack/react-table/legacy` | the package's exports and its bundled `skills/migrate-v8-to-v9`, version 9.3.8 |
| React DayPicker | `react-day-picker`, `fromMonth`, `react-day-picker/dist/style.css` | v10 prefers `@daypicker/react`, removed every v9-deprecated prop (`fromMonth` is now `startMonth`), styles at `@daypicker/react/style.css` | [DayPicker v8 to v10 guide](https://daypicker.dev/upgrading-v8-to-v10) |
| Recharts | `CategoricalChartState` in handlers and `Customized` | removed in 3.0; custom components render directly, and hooks expose chart state | [Recharts 3.0 release](https://newreleases.io/project/npm/recharts/release/3.0.0) |
| cmdk | items without `Command.List`; `[aria-selected]` presence selectors | `Command.List` required since 1.0; values case-sensitive; aria attributes set to `false` | [cmdk 1.0.0 release](https://github.com/pacocoursey/cmdk/releases/tag/v1.0.0) |
| dnd kit | `DndContext` from `@dnd-kit/core` | the classic package hasn't had a release since December 2024; the new `@dnd-kit/react` (`DragDropProvider`, `useSortable` from `@dnd-kit/react/sortable`) is at 0.5 | [dnd kit sortable guide](https://mintlify.com/clauderic/dnd-kit/guides/sortable) |
| shadcn/ui | Radix primitives by default | Base UI became the default in July 2026; Radix is still supported | [shadcn changelog, July 2026](https://ui.shadcn.com/docs/changelog/2026-07-base-ui-default) |

Two packages now ship guidance for agents inside `node_modules`: TanStack Table (`skills/`) and
Recharts (`AGENTS.md`). `ui_stack.py check` points them out when they're installed.

## What to paste instead of links

`ui_stack.py prompt app/` prints, for each library the project uses: the package to import, the
installed version, the traps from the table above and the accessibility rules, then asks the agent
to type-check and say which versions it coded against. If you can't run the script, the short
version is: name the package and major version for every library, say "check the installed types
before writing code", and point at any docs the package ships in `node_modules`.

## Before you add one

- **Already there?** shadcn/ui's Command, Carousel, Input OTP, Calendar, Chart, Data Table and
  Sonner components already use cmdk, Embla, input-otp, DayPicker, Recharts, TanStack Table and
  Sonner.
- **One library per job.** Two toast or two drag-and-drop libraries in one app is a smell;
  `ui_stack.py check` flags it.
- **Before 1.0, upgrade on purpose.** NumberFlow, Floating UI's React package and `@dnd-kit/react`
  are still 0.x, where a minor version can break.
- **Accessibility comes with conditions.** Keep dnd kit's keyboard sensor, a real "Choose files"
  button beside a dropzone, Recharts' accessibility layer and NumberFlow's reduced-motion default.

## Self-check

<details><summary>The agent's table code imports useReactTable and the build fails on TanStack Table 9. What's the quickest safe fix?</summary>

Import `useLegacyTable` and the `get*RowModel` functions from `@tanstack/react-table/legacy` to
get building, then move to `useTable` with `tableFeatures` using the package's bundled
`skills/migrate-v8-to-v9`.
</details>

<details><summary>package.json has both react-day-picker and @daypicker/react. Two date libraries?</summary>

No, one library under two names: in v10, `@daypicker/react` is the preferred name and
`react-day-picker` stays for compatibility. Keep `@daypicker/react` and update the imports.
</details>

<details><summary>Your app uses Base UI popovers. Should you add Floating UI for a tooltip?</summary>

No. Base UI positions its own popups; add `@floating-ui/react` only for a custom floating element
no component gives you.
</details>

<details><summary>A teammate adds react-beautiful-dnd for a sortable list. What do you say?</summary>

It's deprecated on npm. Use dnd kit, and pick one API (classic `@dnd-kit/core` or the new
`@dnd-kit/react`) for the whole app.
</details>

## Sources

- The post itself (independent creator, 2026); text not copied.
- npm registry, December 29, 2026: versions, licences and deprecation notices for all thirteen
  packages and the retired ones.
- The links in the "what changed" table.

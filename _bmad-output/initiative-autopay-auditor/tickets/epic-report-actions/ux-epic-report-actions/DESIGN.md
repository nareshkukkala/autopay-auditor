---
name: AutoPay Auditor Report
description: Plain, trustworthy money UI. Mobile-first at 375 px. Extends the shipped upload page; no parent design system exists yet.
colors:
  surface-base: '#FAFAFA'
  surface-raised: '#FFFFFF'
  ink-primary: '#1A1A1A'
  ink-secondary: '#555555'
  border-hairline: '#DDDDDD'
  action-primary: '#1A56DB'
  action-primary-ink: '#FFFFFF'
  danger-ink: '#B00020'
  danger-surface: '#FDECEE'
  warn-ink: '#8A5A00'
  warn-surface: '#FFF8E1'
  ok-ink: '#1B6E3C'
  ok-surface: '#E8F5EC'
  info-ink: '#1A56DB'
  info-surface: '#EAF1FF'
typography:
  body:
    fontFamily: system-ui, sans-serif
    fontSize: 16px
    lineHeight: 1.5
    fontWeight: 400
  title:
    fontFamily: system-ui, sans-serif
    fontSize: 24px
    lineHeight: 1.25
    fontWeight: 700
  total:
    fontFamily: system-ui, sans-serif
    fontSize: 32px
    lineHeight: 1.1
    fontWeight: 700
  meta:
    fontFamily: system-ui, sans-serif
    fontSize: 14px
    lineHeight: 1.4
    fontWeight: 400
rounded:
  sm: 6px
  md: 8px
  full: 9999px
spacing:
  '1': 4px
  '2': 8px
  '3': 12px
  '4': 16px
  '5': 24px
  '6': 32px
  touch: 44px
  column: 36rem
components:
  item-card:
    backgroundColor: '{colors.surface-raised}'
    textColor: '{colors.ink-primary}'
    rounded: '{rounded.md}'
    padding: '{spacing.4}'
  action-button:
    backgroundColor: '{colors.surface-raised}'
    textColor: '{colors.ink-primary}'
    rounded: '{rounded.sm}'
    height: '{spacing.touch}'
  action-button-selected:
    backgroundColor: '{colors.action-primary}'
    textColor: '{colors.action-primary-ink}'
  flag-chip-warn:
    backgroundColor: '{colors.warn-surface}'
    textColor: '{colors.warn-ink}'
    rounded: '{rounded.full}'
  flag-chip-danger:
    backgroundColor: '{colors.danger-surface}'
    textColor: '{colors.danger-ink}'
    rounded: '{rounded.full}'
  notice-info:
    backgroundColor: '{colors.info-surface}'
    textColor: '{colors.ink-primary}'
    rounded: '{rounded.md}'
  notice-ok:
    backgroundColor: '{colors.ok-surface}'
    textColor: '{colors.ink-primary}'
    rounded: '{rounded.md}'
---

## Brand & Style

This epic adds the first real product screens to a plain upload page. No `ux-system` or parent `DESIGN.md` exists, so this file carries the full token set it needs and keeps every value from the shipped [globals.css](../../../../../apps/web/app/globals.css). The look stays calm and factual: white cards on a light grey page, one blue action color, system font. Money is the hero. Nothing sells, nothing celebrates.

## Colors

The palette adds status tints to the existing page, card, border, blue and red.

- `{colors.action-primary}` marks the selected action and the main button. It never marks a flag.
- `{colors.warn-ink}` on `{colors.warn-surface}` marks flags that ask for a look: price up, maybe unused, we do not recognise it.
- `{colors.danger-ink}` on `{colors.danger-surface}` marks flags that mean money left wrongly: charged twice, charged after cancel. It also marks error text.
- `{colors.ok-ink}` on `{colors.ok-surface}` marks a confirmed good result: saved, cancellation worked.
- `{colors.info-ink}` on `{colors.info-surface}` holds neutral notices, including the bank-decides note.

Color never carries meaning alone. Every chip holds a text label.

## Typography

One family: `system-ui`. `{typography.total}` shows the yearly total only. `{typography.title}` heads each screen. `{typography.body}` holds all content. `{typography.meta}` holds raw narration, dates and helper lines. Rupee amounts use Indian digit grouping (₹1,23,456) and tabular figures.

## Layout & Spacing

Single column. Content width stays at `{spacing.column}` on phones and tablets and is centered on desktop. Page padding is `{spacing.4}`. Gaps between cards are `{spacing.3}`. Gaps inside a card are `{spacing.2}` to `{spacing.3}`. Every tap target is at least `{spacing.touch}` tall and 44 px wide. The Keep, Cancel and Dispute control shares the card width in three equal parts.

## Elevation & Depth

None. Cards use a `{colors.border-hairline}` 1 px border on `{colors.surface-raised}`. The sticky summary bar uses a top border, not a shadow.

## Shapes

`{rounded.md}` for cards and notices. `{rounded.sm}` for buttons and inputs. `{rounded.full}` for flag chips only.

## Components

- **Item card** — merchant name (`{typography.body}`, bold), channel and frequency line (`{typography.meta}`), yearly cost right-aligned, flag chips below, action control at the bottom. Cards with an open prompt carry a `{colors.warn-ink}` 3 px left border.
- **Action control** — three buttons: Keep, Cancel, Dispute. Unselected state is `{components.action-button}`. Selected state is `{components.action-button-selected}`. No button starts selected.
- **Flag chip** — icon plus text label. Warn and danger variants map to `{components.flag-chip-warn}` and `{components.flag-chip-danger}`.
- **Notice** — `{components.notice-info}` for neutral notes, `{components.notice-ok}` for confirmations. Error notices use `{colors.danger-ink}` text on `{colors.danger-surface}`.
- **Totals header** — yearly total in `{typography.total}`, monthly total and item count in `{typography.meta}`.
- **Savings bar** — sticky at the bottom of the report once one item is Cancel or Dispute. Top hairline border, `{colors.surface-raised}` fill.
- **Step list** — ordered list. Each step has a number, one instruction, and a text button "This step didn't match".

## Do's and Don'ts

| Do | Don't |
| --- | --- |
| Show the raw narration under every merchant name | Show a guessed name with no source line |
| Pair every chip color with words | Rely on red or amber alone |
| Keep one blue button per screen state | Style Cancel as a red destructive button; cancelling a mandate is the goal |
| Show API strings for amounts and dates as given | Add, subtract or round amounts in the browser |
| Use plain verbs: Keep, Cancel, Dispute | Use "Optimize", "Save now", or fear words |

# Design-System.md — CYBER-137 UI Design System

Applies to the CYBER-137 operator dashboard. Personality: **trustworthy, technical, clean, professional.** The UI must make one distinction visually unmistakable: **"deleted from the file" ≠ "credential is dead."**

---

## 1. Design Principles

1. **Evidence over decoration.** Every status shown is traceable to evidence. Show *why* (rule, check time, provider result), not just a badge.
2. **Never display a raw secret.** Masked by default everywhere (see §12.3).
3. **Unknown is a first-class state.** `Unknown` is never styled as "safe" or "green." It gets its own colour and icon.
4. **Separate the four lifecycle stages visually:** Detect → Validate → Rotate/Revoke → Verify.
5. **Calm density.** Dense data tables for experts, with generous whitespace around them and clear hierarchy.
6. **Colour is never the only signal.** Always pair colour with icon + text label.
7. **Predictable and consistent.** Same component, same behaviour, everywhere.
8. **Safe actions are easy; dangerous actions are deliberate.** Rotation/revocation requires explicit confirmation.

## 2. Recommended UI Stack

**Tailwind CSS + shadcn/ui (Radix primitives) + lucide-react icons + Recharts** for charts, **TanStack Table** for data tables, **react-hook-form + zod** for forms, **sonner** (or shadcn Toast) for toasts.
Rationale: accessible primitives (focus management, ARIA), full control over tokens, easy dark mode, strong fit for AI-agent generation.

All colours/spacing/radii are defined as CSS variables in `globals.css` and mapped in `tailwind.config.ts` (see §14). Components must reference tokens, never raw hex values.

## 3. Colour Palette

### 3.1 Brand
| Token | Hex | Use |
|-------|-----|-----|
| `--primary-50` | `#EEF4FF` | Tinted backgrounds |
| `--primary-100` | `#DCE8FF` | Hover tint |
| `--primary-500` | `#2F6BFF` | Links, focus ring (dark) |
| `--primary-600` | `#1F55E0` | **Primary** buttons, active nav |
| `--primary-700` | `#1844B5` | Primary hover/pressed |
| `--primary-900` | `#0F2A6B` | Dark emphasis |
| `--secondary-600` | `#0E7C86` | Secondary actions, validation/"verify" accents (teal) |
| `--secondary-100` | `#D5F1F3` | Secondary tints |
| `--accent-500` | `#7C4DFF` | Accent: evidence/audit highlights, charts series 3 (violet) |
| `--accent-100` | `#EDE7FF` | Accent tint |

### 3.2 Neutrals (light mode)
| Token | Hex | Use |
|-------|-----|-----|
| `--bg` | `#F6F8FB` | App background |
| `--surface` | `#FFFFFF` | Cards, tables, modals |
| `--surface-2` | `#F0F3F8` | Table header, inset panels |
| `--border` | `#D9E0EA` | Default borders |
| `--border-strong` | `#B8C3D3` | Input borders |
| `--text` | `#0F172A` | Primary text |
| `--text-muted` | `#475569` | Secondary text |
| `--text-subtle` | `#64748B` | Captions (≥ 4.5:1 on white) |
| `--text-on-primary` | `#FFFFFF` | Text on primary |

### 3.3 Semantic
| Role | Base | Tint bg | Text on tint | Border |
|------|------|---------|--------------|--------|
| Success | `#15803D` | `#DCFCE7` | `#14532D` | `#86EFAC` |
| Warning | `#B45309` | `#FEF3C7` | `#78350F` | `#FCD34D` |
| Danger | `#B91C1C` | `#FEE2E2` | `#7F1D1D` | `#FCA5A5` |
| Info | `#0369A1` | `#E0F2FE` | `#0C4A6E` | `#7DD3FC` |

### 3.4 Severity (see §9.14 for components)
| Severity | Solid | Tint bg | Text on tint | Icon (lucide) |
|----------|-------|---------|--------------|---------------|
| Critical | `#9F1239` | `#FFE4E6` | `#881337` | `ShieldAlert` |
| High | `#C2410C` | `#FFEDD5` | `#7C2D12` | `AlertTriangle` |
| Medium | `#A16207` | `#FEF9C3` | `#713F12` | `AlertCircle` |
| Low | `#1D4ED8` | `#DBEAFE` | `#1E3A8A` | `Info` |
| Info | `#475569` | `#E2E8F0` | `#1E293B` | `CircleDot` |

### 3.5 Credential validity status
| Status | Colour | Icon | Meaning |
|--------|--------|------|---------|
| **Active** | Danger `#B91C1C` on `#FEE2E2` | `KeyRound` + `Zap` | Credential still works — urgent |
| **Inactive** | Success `#15803D` on `#DCFCE7` | `ShieldCheck` | Credential no longer authorises |
| **Unknown** | Violet `#6D28D9` on `#EDE9FE` | `HelpCircle` | Could not determine — treat as unsafe |
| **Not checked** | Neutral `#475569` on `#E2E8F0` | `Minus` | No validation attempted |

### 3.6 Remediation/workflow status
`Open` (Danger tint), `In Review` (Info), `Remediating` (Warning), `Remediated – Verified` (Success + `BadgeCheck`), `False Positive` (Neutral), `Accepted Risk` (Warning outline), `Reopened` (Danger outline).

### 3.7 Dark mode
| Token | Hex |
|-------|-----|
| `--bg` | `#0B1220` |
| `--surface` | `#111A2E` |
| `--surface-2` | `#16213A` |
| `--border` | `#243250` |
| `--border-strong` | `#33466D` |
| `--text` | `#E6ECF8` |
| `--text-muted` | `#A9B6CF` |
| `--text-subtle` | `#8595B3` |
| `--primary-500` (buttons) | `#4C82FF` (text on it `#08122B`) |
| Success / Warning / Danger / Info base | `#4ADE80` / `#FBBF24` / `#F87171` / `#38BDF8` |
| Success/Warning/Danger/Info tint bg | `#0F2E1C` / `#33260A` / `#3A1215` / `#0B2A3D` |
| Severity Critical/High/Medium/Low/Info solid | `#FB7185` / `#FB923C` / `#FACC15` / `#60A5FA` / `#94A3B8` |

Default theme follows `prefers-color-scheme`; a user toggle persists the preference. All contrast rules in §10 apply to both themes.

## 4. Typography

**Headings & body:** `Inter` (fallback: `system-ui, -apple-system, "Segoe UI", Roboto, sans-serif`).
**Monospace (fingerprints, SHAs, paths, code, masked secrets):** `JetBrains Mono` (fallback: `ui-monospace, SFMono-Regular, Menlo, Consolas, monospace`).

| Style | Size / Line height | Weight | Letter spacing |
|-------|--------------------|--------|----------------|
| H1 | 32px / 40px (2rem/2.5rem) | 700 | -0.02em |
| H2 | 28px / 36px | 700 | -0.015em |
| H3 | 24px / 32px | 600 | -0.01em |
| H4 | 20px / 28px | 600 | 0 |
| H5 | 18px / 26px | 600 | 0 |
| H6 | 16px / 24px | 600 | 0 |
| Body (default) | 14px / 22px | 400 | 0 |
| Body large | 16px / 24px | 400 | 0 |
| Small | 13px / 20px | 400 | 0 |
| Caption | 12px / 16px | 500 | 0.01em |
| Overline/label | 11px / 16px | 600 uppercase | 0.08em |
| Mono | 13px / 20px | 500 | 0 |

Weights used: 400 regular, 500 medium, 600 semibold, 700 bold. Max line length for prose: 72 characters.

## 5. Spacing Scale (4px base)

`0:0 · 1:4 · 2:8 · 3:12 · 4:16 · 5:20 · 6:24 · 8:32 · 10:40 · 12:48 · 16:64 · 20:80` (px)
Defaults: card padding 24 (16 on mobile); table cell 12×16; form field gap 16; section gap 32; page padding 24 (desktop) / 16 (mobile).

## 6. Border Radius

`--radius-sm 4px` (badges, checkboxes) · `--radius-md 8px` (buttons, inputs) · `--radius-lg 12px` (cards, modals) · `--radius-xl 16px` (large panels) · `--radius-full 9999px` (pills, avatars, toggles).

## 7. Elevation / Shadows

| Level | Use | Light value |
|-------|-----|-------------|
| 0 | Flat | none, 1px border |
| 1 | Cards | `0 1px 2px rgba(15,23,42,.06), 0 1px 1px rgba(15,23,42,.04)` |
| 2 | Dropdowns, popovers | `0 4px 12px rgba(15,23,42,.10)` |
| 3 | Modals, command palette | `0 12px 32px rgba(15,23,42,.18)` |
| 4 | Toasts | `0 8px 24px rgba(15,23,42,.22)` |

In dark mode, rely on border + lighter surface instead of heavy shadows (use `rgba(0,0,0,.5)` at the same offsets).

## 8. Grid and Layout

- **App shell:** left sidebar (256px expanded / 72px collapsed) + top bar (64px) + content.
- **Content grid:** 12 columns, 24px gutters (16px on tablet/mobile). Max content width 1440px; centred.
- **Page structure:** page header (title H1/H2, breadcrumb, primary action right-aligned) → filters/toolbar → content.
- **Dashboard:** KPI row of 4 cards (span 3 each) → charts row (8 + 4) → tables row (12).
- **Finding detail:** two-column: main (8 cols: summary, location/context, timeline) + side (4 cols: risk score, validity, actions, evidence).
- Layout uses CSS grid/flex; no fixed pixel widths on content containers.

## 9. Component Specifications

### 9.1 Buttons
Height: 40px default (32 small, 48 large). Padding 0 16px. Radius 8px. Font 14px/600. Icon gap 8px. Min tap target 44×44 on touch.
| Variant | Default | Hover | Pressed | Focus |
|---------|---------|-------|---------|-------|
| Primary | bg `primary-600`, text white | `primary-700` | `primary-900` | 2px ring `primary-500` + 2px offset |
| Secondary | bg `surface`, 1px border `border-strong`, text `text` | bg `surface-2` | darker `surface-2` | same ring |
| Ghost | transparent, text `primary-600` | bg `primary-50` | `primary-100` | same ring |
| Danger | bg `danger` (`#B91C1C`), text white | `#991B1B` | `#7F1D1D` | ring `#F87171` |
| Disabled | bg `#E2E8F0`, text `#64748B`, `cursor:not-allowed`, no shadow | — | — | not focusable if `aria-disabled` and non-interactive |
Loading: replace icon with 16px spinner, keep width, set `aria-busy="true"`, disable repeat clicks.
**Rotate / Revoke buttons use Danger variant and always open a confirmation modal.**

### 9.2 Inputs, Search, Dropdowns, Checkboxes, Toggles
- **Text input:** 40px high, radius 8, border `border-strong`, bg `surface`, padding 0 12px. Focus: border `primary-600` + 2px ring. Error: border `danger`, helper text below in danger colour with icon. Label above (14px/500), helper text 13px muted. Required fields marked with "(required)" text, not just `*`.
- **Search bar:** input with leading `Search` icon, trailing clear button, placeholder "Search by file path or fingerprint…", `role="search"`. Debounce 300ms. Never searches raw secret values.
- **Dropdown/Select:** Radix Select; same size as input; max menu height 320px with scroll; selected item shows check icon; keyboard type-ahead.
- **Multi-select filter chips:** pill chips with remove (×) buttons, each with accessible name "Remove filter: High severity".
- **Checkbox:** 18×18, radius 4, checked bg `primary-600` with white check. Label clickable.
- **Toggle (switch):** 40×22 track, 18px thumb; on = `primary-600`; includes visible "On/Off" text for critical settings.
- **Textarea / code input (rule regex):** monospace, resizable vertically, with live validation and test panel.

### 9.3 Cards
bg `surface`, 1px `border`, radius 12, padding 24, elevation 1. Header (H5 + optional action), body, optional footer separated by 1px border. Clickable cards: hover elevation 2 and `cursor:pointer`, whole card is a link/button with focus ring.

### 9.4 Tables
- Header row bg `surface-2`, 12px/600 uppercase labels, sticky on scroll. Row height 48px (compact 40). Row hover bg `primary-50`. Zebra not used.
- Columns for findings: Severity · Validity · Secret type · Location (mono path:line) · Commit (mono short SHA) · Repo/branch · Status · Detected · Actions.
- Sortable columns show `aria-sort`. Pagination footer (page size 25/50/100). Bulk-select checkbox column with "x selected" bar.
- Secrets column shows masked value in mono: `AKIA••••••••••XY` — never the raw value.
- Wide tables scroll horizontally inside their container; first column sticky on mobile.
- Table states: loading (skeleton rows), empty (empty state), error (error state with retry).

### 9.5 Tabs
Underline style; active tab: 2px `primary-600` underline + text `text`; inactive `text-muted`. Radix Tabs with arrow-key navigation. Tabs on Finding detail: Overview · History & Locations · Validity · Remediation · Evidence · Activity.

### 9.6 Modals
Radix Dialog. Widths: 480 (confirm), 640 (form), 880 (large). Radius 12, elevation 3, backdrop `rgba(15,23,42,.55)`. Focus trapped; focus returns to trigger; `Esc` closes unless destructive action in progress; title is `aria-labelledby`. Footer: secondary (left of primary), primary right-aligned.
**Destructive confirmation modal** (rotate/revoke): shows target (repo, provider account, masked credential, environment "SANDBOX"), consequences, requires typing the word `ROTATE` (or provider/account name) to enable the Danger button.

### 9.7 Tooltips
Radix Tooltip; dark bg (`#0F172A`, text white) in light mode, 12px text, radius 6, padding 6×10, 300ms delay, max width 280. Shown on hover **and** keyboard focus. Never the sole source of essential information.

### 9.8 Badges / Tags
Height 22, padding 0 8, radius full (status) or 4 (tags), 12px/600. Always include icon or text. Types: severity, validity, workflow status, secret category, engine (mono), "Historical only" (accent), "In HEAD" (neutral).

### 9.9 Alerts (inline banners)
Radius 8, 1px border in semantic border colour, tint bg, 16px padding, leading icon, title (14/600) + description, optional action link. `role="alert"` for danger, `role="status"` otherwise. Variants: info, success, warning, danger.
Required banners: *"Deleted from the latest file is not remediation — this credential is still Active."* (Danger) and *"Validity could not be determined. Treat as exposed."* (Unknown/violet).

### 9.10 Toast Notifications
Bottom-right (top-center on mobile), width 360, elevation 4, auto-dismiss 5s (errors 8s, persists on hover/focus), dismiss button, `aria-live="polite"` (assertive for errors). Max 3 stacked. Toasts never contain secrets.

### 9.11 Empty States
Centred illustration-free icon (48px, muted), H5 title, one sentence of body, primary CTA. Examples: "No repositories connected yet — Connect repository"; "No findings. History scanned on {date}, {n} commits, {m} branches." (empty state must state coverage so it can't be mistaken for "history never searched").

### 9.12 Loading States
Skeletons (shimmer, `prefers-reduced-motion` → static) for tables, cards, charts. Scan progress: determinate bar with stage label (Cloning → Scanning history → Validating → …), counts, elapsed time, Cancel button. Page-level spinner only for initial route load.

### 9.13 Error States
Inline error panel: danger icon, plain-language message, error code/correlation ID (mono, copyable), Retry button. Never expose stack traces or secrets. Distinguish *failed* (red) from *degraded/partial* (amber) from *Unknown validity* (violet).

### 9.14 Severity Indicators
Pill with icon + label (see §3.4). Variants: **pill** (tables), **bar** (score meter 0–100 in finding detail: 0–19 Info, 20–39 Low, 40–59 Medium, 60–79 High, 80–100 Critical), **dot** (compact lists, always with `aria-label="Severity: High"`). Order everywhere: Critical → High → Medium → Low → Info.

### 9.15 Navigation Sidebar
Width 256 (collapsed 72 with tooltips). bg `surface`, right border. Logo + product name top. Items (icon + label, 40px high, radius 8): **Dashboard · Repositories · Scans · Findings · Remediation · Rules · Alerts · Reports · Evaluation · Audit Log · Settings** (Evaluation, Audit Log, Settings visible by role). Active item: bg `primary-50`, text `primary-700`, 3px left indicator, `aria-current="page"`. Section label overline for groups ("Operate", "Govern", "Admin"). On mobile it becomes an off-canvas drawer.

### 9.16 Top Bar
64px, bg `surface`, bottom border. Left: page breadcrumb (mobile: hamburger). Centre/left: global search. Right: team switcher (lists only the teams the user belongs to; the current team name is always visible and scopes all data), environment chip (**SANDBOX / LAB** — always visible), alerts bell with unread count (`aria-label="3 unread alerts"`), theme toggle, user menu (role shown).

### 9.17 Dashboard Widgets
- **KPI card:** label (overline), value (32/700), delta chip, mini sparkline. Cards: *Active credentials*, *Unknown validity*, *Historical-only findings*, *Remediation verified %*.
- **Findings by severity:** horizontal stacked bar (severity colours + labels + counts).
- **Validity breakdown:** donut with Active/Inactive/Unknown/Not checked + legend with counts (not colour only).
- **Lifecycle funnel:** Detected → Validated → Rotated → Verified (counts and conversion).
- **Scan activity:** line/area chart, last 30 days.
- **Recent scans** and **Open alerts** tables.
- Charts: Recharts, accessible `<title>/<desc>`, data-table fallback toggle, colour-blind-safe palette (primary, teal, violet, amber, slate).

### 9.18 Lifecycle Stepper (domain-specific)
Horizontal 4-step component: **Detect · Validate · Rotate/Revoke · Verify**. States per step: not started (outline), in progress (spinner), done (check, success), failed (x, danger), unknown (help, violet). Each step expandable to show timestamp, actor/adapter, redacted result, evidence ID. Vertical on mobile.

### 9.19 Masked Secret Display (domain-specific)
Mono, pill-shaped chip: `ghp_••••••••••••a9F2` or fingerprint `fp:3f9a…c21e`. Copy button copies the **fingerprint**, not the secret.
**Reveal control (team admins only):** a ghost button "Reveal" with a lock icon, rendered **only** for the `team_admin` of the owning team and only if reveal is enabled for the team. It opens a modal (640px) titled "Reveal secret" that states "This action is logged and other team admins will be notified", with a required Reason textarea (min 10 characters) and password re-entry. On success the value appears in a mono panel with a visible countdown (30 s), a "Hide now" button, and then re-masks automatically. The panel has `aria-live="polite"` announcing "secret revealed, hides in 30 seconds"; no copy-to-clipboard of the revealed value is offered. For developers, viewers, auditors and platform admins the control does not exist (not merely disabled).
An "Access log" tab on the finding shows who revealed it, when and why.

### 9.20 Code/Diff Context Viewer
Mono 13px, line numbers, the matched span highlighted and **masked**, ±5 lines of context, commit header (short SHA, author, date), "Added / Removed in this commit" gutter marker (+/−, colour + symbol).

## 10. Accessibility Requirements (WCAG 2.1 AA)

- **Contrast:** body text ≥ 4.5:1; large text (≥ 18.66px bold or ≥ 24px) ≥ 3:1; UI components, icons, focus rings, chart elements ≥ 3:1 against adjacent colours. Verify both themes (automated check with axe + manual spot checks).
- **Colour independence:** status/severity/validity always carry icon + text.
- **Keyboard:** every interactive element reachable by Tab in logical order; visible focus; no keyboard traps (except intentional modal trap with Esc exit); skip-to-content link as first focusable element; table row actions reachable by keyboard; menus use arrow keys; shortcuts (e.g., `/` focus search, `g f` go to findings) are documented and can be disabled.
- **Focus states:** 2px solid ring `primary-500` with 2px offset (`outline-offset`); never `outline: none` without replacement. Danger ring `#F87171`.
- **ARIA:** landmarks (`header`, `nav`, `main`, `aside`); `aria-label` for icon-only buttons; `aria-current` for active nav; `aria-sort` on sortable headers; `aria-live` regions for toasts, scan progress and alerts; `aria-busy` on loading regions; dialogs with `role="dialog"`, `aria-modal`, labelled title/description; badges expose full text ("Validity: Unknown") to screen readers.
- **Screen readers:** form fields have programmatic labels and `aria-describedby` for help/error; errors announced on submit and focus moved to first invalid field; charts have text summaries and data-table alternatives; masked secrets announced as "secret value hidden".
- **Motion:** respect `prefers-reduced-motion`; no auto-playing animations >5 s.
- **Targets:** minimum 24×24 CSS px (44×44 on touch).
- **Language & zoom:** `lang="en"`; layout works at 200% zoom and 320px width without horizontal page scroll.

## 11. Responsive Behaviour

| Breakpoint | Range | Behaviour |
|------------|-------|-----------|
| Mobile | < 640px | Single column; sidebar → drawer; tables → horizontally scrollable with sticky first column or card-list variant; modals full-screen sheets; filters in a bottom sheet; KPI cards 1-up (2-up ≥ 480) |
| Tablet | 640–1023px | Sidebar collapsed (72px) by default; 6-column grid; KPI 2-up; finding detail stacked (side panel below main) |
| Desktop | 1024–1439px | Sidebar expanded; 12-column grid; KPI 4-up |
| Wide | ≥ 1440px | Content max-width 1440 centred |

Tailwind breakpoints: `sm 640 · md 768 · lg 1024 · xl 1280 · 2xl 1536`. Mobile-first classes. Destructive actions (rotate/revoke) remain available on mobile but with the same confirmation.

## 12. Content & Interaction Rules

### 12.1 Voice
Plain, precise, non-alarmist. Use "Active credential" not "CRITICAL BREACH". Explain next step. Use consistent terms: *Finding, Credential, Validity, Rotate/Revoke, Verify, Evidence.*

### 12.2 Required language distinctions
- "**Removed from HEAD**" / "**Present in history**" / "**Credential Active**" / "**Remediation verified**" are four separate labels; never merge them into "fixed".
- Never label `Unknown` as "OK", "Safe", or "Clean".
- Zero-finding scans must say what was covered (commits, branches, engines, date).

### 12.3 Secret handling in UI
Masked by default; never in URLs, page titles, tooltips, `localStorage`, analytics, console logs, or error messages; copy copies fingerprints; screenshots/exports are masked. The **only** exception is the audited team-admin Reveal (§9.19), shown in memory for a limited time.

### 12.4 Timestamps
Relative in lists ("2h ago") with absolute UTC ISO in tooltip/`<time datetime>`; detail pages show absolute time with timezone.

## 13. Do's and Don'ts

**Do**
- Use tokens and the specified components; keep spacing on the 4px scale.
- Pair colour with icon and text; show coverage and timestamp for every status.
- Show `SANDBOX` environment chip on all pages that can trigger provider actions.
- Provide loading, empty, error, and degraded states for every data view.
- Use mono font for SHAs, fingerprints, paths, rule IDs.
- Confirm destructive actions with context.

**Don't**
- Don't use raw hex values in components or invent new colours.
- Don't show raw secrets anywhere, including "just for debugging"; the audited team-admin Reveal is the single exception.
- Don't style `Unknown` as success or hide it in aggregate numbers.
- Don't use red for non-error decoration or more than one primary button per view.
- Don't rely on hover-only interactions or tooltip-only information.
- Don't ship a screen without keyboard and screen-reader checks.
- Don't use dashboards that only show numbers — each number must link to the underlying findings/evidence.

## 14. Token Implementation (reference)

```css
/* globals.css */
:root{
  --bg:#F6F8FB; --surface:#FFFFFF; --surface-2:#F0F3F8;
  --border:#D9E0EA; --border-strong:#B8C3D3;
  --text:#0F172A; --text-muted:#475569; --text-subtle:#64748B;
  --primary:#1F55E0; --primary-hover:#1844B5; --primary-tint:#EEF4FF; --ring:#2F6BFF;
  --secondary:#0E7C86; --accent:#7C4DFF;
  --success:#15803D; --warning:#B45309; --danger:#B91C1C; --info:#0369A1;
  --sev-critical:#9F1239; --sev-high:#C2410C; --sev-medium:#A16207; --sev-low:#1D4ED8; --sev-info:#475569;
  --val-active:#B91C1C; --val-inactive:#15803D; --val-unknown:#6D28D9; --val-unchecked:#475569;
  --radius-sm:4px; --radius-md:8px; --radius-lg:12px; --radius-xl:16px;
}
@media (prefers-color-scheme: dark){
  :root:not([data-theme="light"]){
    --bg:#0B1220; --surface:#111A2E; --surface-2:#16213A;
    --border:#243250; --border-strong:#33466D;
    --text:#E6ECF8; --text-muted:#A9B6CF; --text-subtle:#8595B3;
    --primary:#4C82FF; --primary-hover:#6B97FF; --primary-tint:#14214A; --ring:#6B97FF;
    --success:#4ADE80; --warning:#FBBF24; --danger:#F87171; --info:#38BDF8;
    --sev-critical:#FB7185; --sev-high:#FB923C; --sev-medium:#FACC15; --sev-low:#60A5FA; --sev-info:#94A3B8;
    --val-active:#F87171; --val-inactive:#4ADE80; --val-unknown:#A78BFA; --val-unchecked:#94A3B8;
  }
}
:root[data-theme="dark"]{ /* same dark values as above */ }
```

Tailwind: extend `colors` with `primary`, `surface`, `border`, `sev.{critical,high,medium,low,info}`, `val.{active,inactive,unknown,unchecked}` referencing these variables; `fontFamily.sans = ["Inter", ...]`, `fontFamily.mono = ["JetBrains Mono", ...]`.

## 15. Key Screens (for the agent)

1. **Login** — centred card, email/password, error summary, lockout message.
2. **Dashboard** — KPI cards, severity bar, validity donut, lifecycle funnel, recent scans, open alerts.
3. **Repositories** — table + "Connect repository" modal (path/URL, authorized-for-testing checkbox, provenance fields).
4. **Scan detail** — progress/stepper, engine comparison, coverage summary (commits, branches), findings.
5. **Findings list** — filter toolbar + table + bulk actions.
6. **Finding detail** — tabs, lifecycle stepper, risk meter, validity panel, remediation actions, evidence.
7. **Remediation** — queue of Active findings, rotate/revoke with confirmation, verification results.
8. **Rules** — rule list, rule editor with test panel and version history, allowlists.
9. **Alerts**, **Reports** (generate/export), **Evaluation** (fixtures, KPI table with "not yet measured" state, NT-1…NT-5 results), **Audit Log** (with integrity-check indicator), **Settings**.

# Focus Monster — UI Style Guide

A neo-brutalist, sticker-energy system: warm cream paper, near-black ink, hard
offset shadows, and a cast of saturated monster colors. Built for an attention-
guarding focus app where playful illustration meets utility.

> **Companion files**
> - `Design System.html` — visual reference of every token & component
> - `Main Interface.html` — applied screens (Setup + Session)
> - `app.css` — production tokens & component CSS
> - `app.jsx` — React components (Mascot, Sticker, screens)

---

## 1. Brand voice

| Principle | What it means in UI |
|---|---|
| **Warm, not sterile** | Paper backgrounds (`#F4EEDC` / `#FBF6E6`), never plain white. A faint 24px grid is always behind. |
| **Ink first** | Every border, every label, every shadow is the same near-black `#14110A`. No greys for borders. |
| **Hard, not soft** | Shadows are flat offsets (`4 4`, `6 6`, `10 10`). Never `blur()`. Never gradient drop shadows. |
| **Few voices** | Three families only: a chunky display, a humanist body, a mono for meta. |
| **Stickers, not chrome** | Color enters the page as bordered, tilted "stickers" — circles, pills, mascots — not gradients or glows. |

---

## 2. Color tokens

All tokens live as CSS custom properties on `:root` in `app.css`.

### 2.1 Surfaces (paper)

| Token | Hex | Use |
|---|---|---|
| `--paper` | `#F4EEDC` | Page background |
| `--paper-2` | `#EDE5CB` | Slightly darker fill (track grooves, alt cards) |
| `--paper-3` | `#FBF6E6` | Lightest cream, used for elevated cards/buttons |
| `--paper-card` | `#E9E3CC` | The main "card" frame on Setup/Session |
| `--grid-line` | `rgba(20,16,8,.07)` | Background grid lines |

### 2.2 Ink (text & borders)

| Token | Hex | Use |
|---|---|---|
| `--ink` | `#14110A` | Primary text, all borders, all shadows |
| `--ink-2` | `#2B2620` | Body copy |
| `--ink-3` | `#6B6358` | Mono / meta labels |
| `--ink-4` | `#9E9788` | Disabled, dashed dividers |

### 2.3 Monster palette (accents)

Each monster owns one hue. Use these for fills, never for text on paper.

| Token | Hex | Owner / Meaning |
|---|---|---|
| `--m-green` | `#1F7A3D` | Буба — strict |
| `--m-red` | `#E03A2F` | Хрум — chaotic / `alert` state |
| `--m-yellow` | `#F5C518` | Мотя — sweet / `warning` accent |
| `--m-blue` | `#1856E6` | Кузя — wise / progress fill |
| `--m-purple` | `#7A3FD9` | Джим — kind |
| `--m-orange` | `#F2A23A` | `warning` state |
| `--m-mint` | `#2BB673` | `ok` / monitoring |
| `--m-pink` | `#FF4F8B` | Decorative sticker accent |

### 2.4 Semantic mapping

| State | Background | Text | Notes |
|---|---|---|---|
| `ok` / monitoring | `--m-mint` | `#fff` | Default running state |
| `warning` | `--m-orange` | `--ink` | Phone seen, soft nudge |
| `alert` | `--m-red` | `#fff` | Confirmed distraction, monster shakes |
| `paused` | `--ink` (overlay) | `--paper` | Camera dimmed |

---

## 3. Typography

```
--f-display: "Bagel Fat One", "Bowlby One", system-ui, sans-serif;
--f-text:    "Space Grotesk", "Inter", system-ui, sans-serif;
--f-mono:    "JetBrains Mono", ui-monospace, monospace;
```

| Role | Family | Weight | Size | Letter-spacing | Use |
|---|---|---|---|---|---|
| Display XL | Bagel Fat One | 400 | `clamp(72px, 10vw, 144px)` | `-.01em` | Timer `24:59`, stepper value `25` |
| Display L | Bagel Fat One | 400 | `clamp(40px, 5.2vw, 60px)` | `-.005em` | Card titles ("Ready to Focus?") |
| Display M | Bagel Fat One | 400 | `22–32px` | normal | Monster names, presets |
| Body | Space Grotesk | 400/600 | `15–17px` | normal | Paragraphs, button labels |
| Body S | Space Grotesk | 600 | `14px` | normal | Settings link, tag values |
| Mono S | JetBrains Mono | 700 | `11px` | `.14em` | All ALL-CAPS labels, eyebrows |
| Mono XS | JetBrains Mono | 700 | `10px` | `.14–.20em` | Watermarks, threshold notes |

**Rules**
- Display face = uppercase only when set. Headings stay sentence case.
- Mono is always uppercase + tracked.
- Never use the display face below 22px — it loses readability.
- Body text uses `text-wrap: pretty`.

---

## 4. Spacing & radius

Use a 4-step radius scale. Spacing follows an 8px-ish rhythm; cards live on
multiples of 14/22/32px to feel handmade rather than gridded.

| Token | Value | Use |
|---|---|---|
| `--r-sm` | `8px` | Inline chips, tight controls |
| `--r-md` | `14px` | Stepper buttons, presets, icon buttons |
| `--r-lg` | `22px` | Inset blocks, signal panels |
| `--r-xl` | `32px` | Main cards, camera tile |
| `--r-pill` | `999px` | All buttons, all tags, status bar |

Cards have `padding: 56px 64px 48px`. Panels inside have `padding: 20–24px`.
The watcher strip uses `14px 18px`.

---

## 5. Borders & shadows

The system has **one** border color (`--ink`) at three thicknesses:

| Thickness | Use |
|---|---|
| `2px` | Tags, dashed dividers, stepper pill borders |
| `3px` | Buttons, panels, mascot strokes, monster line |
| `4px` | Main card frame, camera tile |

Shadows are flat offsets only:

| Token | Value | Use |
|---|---|---|
| `--shadow-pop` | `4px 4px 0 0 var(--ink)` | Buttons, watcher strip, tags-on-cards |
| `--shadow-pop-lg` | `6px 6px 0 0 var(--ink)` | Jumbo CTA, camera tile |
| `--shadow-pop-xl` | `10px 10px 0 0 var(--ink)` | Main card |

On hover: shift `-1px,-1px` and grow shadow by 1px. On press: shift `+2px,+2px`
and collapse shadow to `1 1`. Never blur, never animate >120ms.

---

## 6. Components

### 6.1 Buttons

| Variant | Class | Color | Use |
|---|---|---|---|
| Default | `.btn` | `--paper-3` fill, ink text | Pause, Settings |
| Primary | `.btn .btn-primary` | `ink` fill, paper text | Resume, primary action |
| Danger | `.btn .btn-danger` | `--m-red` fill, white text | End session |
| Jumbo | `.btn .btn-jumbo` | inherit | Setup CTA "Start Session" |

All buttons: 3px ink border, pill radius, 14×30 padding, hard offset shadow,
`white-space: nowrap`, uppercase letters left to copy (no forced caps in CSS so
"Start Session" reads naturally).

### 6.2 Stepper (Setup screen)

```
[ −5 ]    25     [ +5 ]
          min
```

- `.step-btn` — 3px ink border, `--r-md`, display face at 32px, `min-width: 88px`
- `.step-value` — display face, clamp(96–144px), `line-height: .9`
- `.step-unit` — body face at 16px, ink-3, 8px below value
- Disabled state: `opacity: .35`. No "min/max reached" toast — buttons just dim.

### 6.3 Tags (status pills)

`.tag` baseline: 2px ink border, pill radius, mono 11px `.1em`. Variants:

- `.solid` — ink fill, paper text → "REC"
- `.warn` — `--m-orange`, ink → "PHONE SEEN"
- `.alert` — `--m-red`, white → "PHONE · 3.0s"
- `.ok` — `--m-mint`, white → "MONITORING"

### 6.4 Card frame

The shared frame for both screens:

```css
.card {
  width: min(820px, 94vw);
  background: var(--paper-card);
  border: 4px solid var(--ink);
  border-radius: var(--r-xl);
  box-shadow: var(--shadow-pop-xl);
  padding: 56px 64px 48px;
  text-align: center;
}
```

Topped by `.card-eyebrow` — a row with brand dot, mono label, and optional
status tag, separated from the body by a `2px dashed var(--ink-4)` divider.

### 6.5 Camera tile

- 4px ink border, `--r-xl`, `--shadow-pop-lg`
- Striped placeholder background (45° repeating, paper-2 / paper-3, 18px stops)
- Head-and-shoulders silhouette in SVG (3px ink stroke) bottom-centered
- Top-left badge cluster (REC + state tags)
- Bottom-right mono watermark "CAMERA · LOCAL ONLY"
- Bottom-left corner mascot reacts to `monsterState`

Overlays:
- **Calibrating** — paper-tinted, 7s ring + "CALIBRATING · SIT NORMALLY"
- **Paused** — ink-tinted at 78%, big `II` glyph, paper text

### 6.6 Mascot

`<Mascot id={…} size={…} state={…}>`

- Round body filled with the monster's color
- 1, 2, or 4 eyes depending on character
- Animation per state: `idle → mascot-float`, `warning → mascot-wobble`,
  `alert → mascot-shake`, `complete → mascot-float`
- Stroke + drop shadow scale with `size`

> Bodies are **placeholders.** Final art will be commissioned illustrations.
> Keep size, palette tokens, and animation hooks the same when swapping in art.

### 6.7 Sticker

Decorative, off-card scatter only — never inside a card.

`<Sticker glyph="?" color="blue" rot={-6} size={76} />`

- Always tilted `±6–20°`
- Always bordered + offset shadow
- Glyphs: `✱ ! ? ✓ # ★`

### 6.8 Monster line (speech)

Pill below the action row, only shown when state ≠ idle and ≠ calibrating.
Uses the warn (yellow, ink) or alert (red, white) palette. Format:

```
БУБА: "Five more minutes. You owe me."
```

Name is display face uppercase; quote is body face italic-style (in straight
quotes, no italic).

### 6.9 Tweaks panel

Use the project's standard `<TweaksPanel>` (right-bottom, draggable, dismissible).
Three sections in this product:

1. **Screen** — radio Entry / Session
2. **Monster** — select character + radio idle/warn/alert
3. **Session** — slider 5–60 min, step 5

---

## 7. Layout patterns

| Surface | Width | Notes |
|---|---|---|
| Page | full viewport, padded `60px 32px` | Grid background always visible |
| Card | `min(820px, 94vw)` | Centered, sticker scatter behind |
| Mobile | `< 640px` | Stepper gap collapses to 16px; actions stack full-width |

The card is **always centered** in both axes. Sticker scatter sits **behind**
the card (`z-index: 0`) and never overlaps the card frame.

---

## 8. Motion

Three loops only — all infinite, all CSS keyframes:

| Animation | Duration | Use |
|---|---|---|
| `float` | 3s ease-in-out | Idle mascot bob (-6px → 0) |
| `wobble` | 0.55s | Warning rotate ±4° |
| `shake` | 0.14s | Alert horizontal ±3px |

Button micro-interactions are 80ms transform/shadow swaps. Page transitions are
**instant** (Setup ↔ Session). Calibration ring fills over 7s linearly.

---

## 9. Content & copy

| Surface | Voice | Example |
|---|---|---|
| Card title | Direct, friendly | "Ready to Focus?" / "Deep work in progress…" |
| Body | Plain, second-person | "Set a session length. КУЗЯ will keep an eye on the room." |
| Mono labels | Functional, ALL CAPS | `MONITORING` · `BREAK NEXT · 5 MIN` |
| Monster speech | In character per cast | КУЗЯ is wise; ХРУМ is chaotic |

Avoid: emoji, exclamation soup, AI-y "Let's get started!" energy. Trust the
typography and stickers to bring warmth.

---

## 10. Handoff checklist

- [ ] Pull custom-property tokens from `app.css` into your design tooling
- [ ] Load Bagel Fat One, Space Grotesk, JetBrains Mono (Google Fonts)
- [ ] Use `Design System.html` as the source of truth when components disagree
- [ ] Replace `<Mascot>` placeholder bodies with commissioned illustrations
      (preserve size, palette tokens, animation classes)
- [ ] Replace striped `<CameraTile>` placeholder with real `<video>` feed —
      keep border, radius, badge cluster, and watermark intact
- [ ] Localize Cyrillic monster names if shipping non-RU markets
- [ ] Honor `prefers-reduced-motion`: disable `float / wobble / shake` loops

---

*v1.0 — Focus Monster design system. Ink-first, paper-warm, sticker-loud.*

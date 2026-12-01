# Jacob Brooke Site Design System

This document defines the visual design language for the personal site (`jacobbrooke95.github.io/Claude-Model-Guide/`). Use this as a reference when creating or modifying pages to ensure consistency while preserving each page's unique character.

---

## Design Philosophy

The site uses a **warm, earthy aesthetic** with coral accents. Pages should feel cohesive but not identical - each page can have unique elements (like the Claude Guide's model colors or Year in Review's activity colors) while sharing the same foundational design language.

**Key principles:**
- Content lives in white card containers against a cream gradient background
- Coral (#e07a5f) is the primary accent color for interactive elements and highlights
- Cards and sections use subtle gradients and shadows for depth
- Interactive elements have smooth hover transitions
- Typography is clean with clear visual hierarchy

---

## Color Palette

### Primary Colors
| Name | Hex | Usage |
|------|-----|-------|
| **Coral** | `#e07a5f` | Primary accent - buttons, links, bullets, tags, highlights |
| **Coral Dark** | `#bc6c5c` | Gradient endpoints, hover states |
| **Coral Medium** | `#c9705e` | Section titles, author names, secondary accents |
| **Coral Hover** | `#a85a4a` | Link hover states |

### Backgrounds
| Name | Hex | Usage |
|------|-----|-------|
| **Page Cream** | `#fdf6e3` | Page background gradient start |
| **Page Tan** | `#f5e6d3` | Page background gradient end |
| **Card White** | `#ffffff` | Main card containers |
| **Card Accent Light** | `#fdf8f5` | Content card gradient start |
| **Card Accent** | `#f9ebe4` | Content card gradient end |

### Text & UI
| Name | Hex | Usage |
|------|-----|-------|
| **Text Primary** | `#333` | Main body text |
| **Text Secondary** | `#666` | Subtitles, descriptions, reviews |
| **Text Dark** | `#2d3436` | Card titles, bold content |
| **Text Muted** | `#636e72` | Dates, captions |
| **Border** | `#f0d9cc` | Card borders |
| **Border Section** | `#f5e6d3` | Section title underlines |
| **Nav Dark** | `#5c4a3d` | Navbar and footer background |

---

## Typography

### Font Stack
```css
font-family: 'Arial', sans-serif;
```

### Type Scale
| Element | Size | Weight | Color | Notes |
|---------|------|--------|-------|-------|
| Page Title (h1) | 2.5em | 300 (light) | `#c9705e` | Centered, in page header |
| Section Title (h2) | 1.4em | normal | `#c9705e` | With bottom border |
| Card Title (h3) | 1.2-1.3em | 600 (semi-bold) | `#2d3436` | Job titles, achievement titles |
| Body Text | 1.1em | normal | `#666` | Bio text, descriptions |
| Small Text | 0.9-0.95em | normal | varies | Dates, reviews, captions |
| Tags/Badges | 0.9em | 500 | white | On coral background |

### Line Heights
- Body text: 1.6
- Bio/paragraph text: 1.8
- List items: 1.5
- Card descriptions: 1.6

---

## Page Structure

### Background
Every page uses the same cream gradient background:
```css
background: linear-gradient(135deg, #fdf6e3 0%, #f5e6d3 100%);
min-height: 100vh;
```

### Main Container
Content lives in a centered container:
```css
.container {
    max-width: 900px;
    margin: 0 auto;
    padding: 20px;
}
```

### Page Card
The primary content wrapper - a white card that "floats" on the gradient background:
```css
.page-card, .bio-card {
    background: white;
    border-radius: 15px;
    box-shadow: 0 10px 30px rgba(0,0,0,0.15);
    overflow: hidden;
    margin-top: 50px;
}
```

---

## Components

### Page Header
Used at the top of content pages (Reads, Claude Guide, etc.):
```css
.page-header {
    text-align: center;
    margin-bottom: 40px;
}

.page-header h1 {
    font-size: 2.5em;
    color: #c9705e;
    margin-bottom: 10px;
    font-weight: 300;
}

.page-header p {
    color: #666;
    font-style: italic;
    font-size: 1.1em;
}
```

### Gradient Header (Profile/Hero)
For pages with a hero section (About page, Now page):
```css
.header, .page-header {
    background: linear-gradient(135deg, #e07a5f 0%, #bc6c5c 100%);
    color: white;
    padding: 40px 30px;
    text-align: center;
}

.page-header h1 {
    font-size: 2.5em;
    font-weight: 300;
    color: white;
    margin-bottom: 10px;
}

.page-header p {
    color: white;
    opacity: 0.9;
    font-size: 1.1em;
}

/* Links in gradient headers */
.page-header a {
    color: white;
    text-decoration: underline;
}
```

### Section Title
Used to divide content sections:
```css
.section-title {
    font-size: 1.4em;
    color: #c9705e;
    margin-bottom: 20px;
    border-bottom: 2px solid #f5e6d3;
    padding-bottom: 8px;
}
```

### Content Cards
For items like experience, achievements, books - anything that's a "card" within the page:
```css
.content-card {
    background: linear-gradient(135deg, #fdf8f5 0%, #f9ebe4 100%);
    padding: 20-25px;
    border-radius: 12px;
    margin-bottom: 20px;
    border: 1px solid #f0d9cc;
    transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.content-card:hover {
    transform: translateY(-3px);
    box-shadow: 0 8px 25px rgba(224, 122, 95, 0.15);
}
```

**Used for:** `.experience-item`, `.achievement-card`, `.book-card`

### Accent Cards (Highlighted Items)
For emphasized content like education, featured items:
```css
.accent-card {
    background: linear-gradient(135deg, #e07a5f 0%, #bc6c5c 100%);
    color: white;
    padding: 20px;
    border-radius: 10px;
    margin-bottom: 15px;
}
```

**Used for:** `.education-item`, featured highlights

### Tags/Skills
Pill-shaped labels:
```css
.tag, .skill {
    background: linear-gradient(135deg, #e07a5f 0%, #bc6c5c 100%);
    color: white;
    padding: 10px 18px;
    border-radius: 25px;
    font-size: 0.9em;
    font-weight: 500;
}
```

### Date Badges
For dates on cards:
```css
.date-badge {
    background: rgba(224, 122, 95, 0.1);
    color: #c9705e;
    padding: 4px 12px;
    border-radius: 15px;
    font-size: 0.9em;
    font-weight: 500;
}
```

### Styled Lists
Lists with coral bullet points:
```css
.styled-list {
    list-style: none;
    padding: 0;
}

.styled-list li {
    padding-left: 20px;
    position: relative;
    margin-bottom: 8px;
    font-size: 0.95em;
    line-height: 1.5;
}

.styled-list li::before {
    content: '•';
    color: #e07a5f;
    font-weight: bold;
    position: absolute;
    left: 0;
}
```

### Card Grids
For responsive card layouts (books, features):
```css
.card-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
    gap: 25px;
}
```

### Links
```css
a {
    color: #c9705e;
    text-decoration: none;
    transition: color 0.2s ease;
}

a:hover {
    color: #a85a4a;
    text-decoration: underline;
}
```

---

## Navigation

Consistent across all pages:
```css
.navbar {
    background-color: #5c4a3d;
    padding: 1rem 0;
}

.nav-links a {
    color: white;
}

.nav-links a:hover,
.nav-links a.active {
    color: #e07a5f;
}
```

---

## Footer

All pages should include the "Built with Claude" footer with consistent styling and date format.

### Footer Styling
```css
.footer {
    text-align: center;
    padding: 20px;
    color: rgba(255,255,255,0.8);
    font-size: 0.9em;
}
```

### Footer Content
```html
<div class="footer">
    <p>Built with Claude 🦀 Wed 01•01•26</p>
</div>
```

### Date Format
- Format: `Day MM•DD•YY` (e.g., `Wed 01•01•26`)
- Use bullet point separator (•) between month, day, and year
- Update the date with each new push to the site
- Day abbreviation: Sun, Mon, Tue, Wed, Thu, Fri, Sat

### Footer Placement
- Place inside the main `.container` div, after the `.page-card`
- The footer text appears on the cream background (not in a dark bar)
- For pages using a dark navbar footer style, adjust color to `#555` or match page styling

---

## Page-Specific Allowances

While the core design language should be consistent, these pages have unique accent colors that complement the coral palette. **All page-specific colors should use warmer, muted tones** that harmonize with the site's earthy aesthetic.

### Claude Guide (`claude-models.html`)
- **Model colors** (warmer tones):
  - Opus: Dusty mauve `#9d7bb0` → `#7a5a8c`
  - Sonnet: Coral-orange `#d4836a` → `#c9705e`
  - Haiku: Sage green `#8fa882` → `#6d8a60`
- **Status badges**: Fresh (sage green), Current (gray), Aging (warm amber), Dated (terracotta)
- **Card structure**: Uses same content-card pattern with model-colored headers

### Year in Review (`year_in_review_2025.html`)
- **Activity colors** (warmer tones):
  - Running: Terracotta `#c4756a` → `#b5635a`
  - Walking: Dusty blue `#7a9bb5` → `#6889a3`
  - Hiking: Sage green `#8fa882` → `#6d8a60`
- **Stats cards**: Cream gradient background with activity-colored numbers
- **Section navigation**: Gradient buttons using activity colors
- **Charts**: Bar charts use terracotta gradient

### Now Page (`now.html`)
- Uses **gradient header** pattern (coral gradient with white text)
- Header subtitle includes link styling: white, underlined
- Content sections use the standard content-card styling

---

## Spacing Reference

| Element | Value |
|---------|-------|
| Container max-width | 900px |
| Container padding | 20px |
| Page card margin-top | 50px |
| Content padding | 40px 30px |
| Section margin-bottom | 35px |
| Card padding | 20-25px |
| Card margin-bottom | 20px |
| Card grid gap | 25px |
| Tag/skill gap | 12px |

---

## Shadow Reference

| Type | Value | Usage |
|------|-------|-------|
| Page card | `0 10px 30px rgba(0,0,0,0.15)` | Main content containers |
| Card hover | `0 8px 25px rgba(224, 122, 95, 0.15)` | Coral-tinted lift effect |
| Image shadow | `0 4px 12px rgba(0,0,0,0.15)` | Book covers, profile images |

---

## Interactive States

All interactive cards should have:
```css
transition: transform 0.2s ease, box-shadow 0.2s ease;

&:hover {
    transform: translateY(-3px);
    box-shadow: 0 8px 25px rgba(224, 122, 95, 0.15);
}
```

Links should have:
```css
transition: color 0.2s ease;
```

---

## Implementation Notes for Future Development

1. **New pages** should use the page-card container pattern
2. **New content sections** should use the content-card styling
3. **Accent colors** (beyond coral) are allowed for page-specific features but should be used sparingly
4. **Hover effects** should always include the translateY lift
5. **Section titles** always use coral with the bottom border
6. **Card grids** use auto-fit with 280px minimum for responsiveness
7. **Each page** can have embedded styles for page-specific components, but should rely on styles.css for shared patterns

---

## File Reference

| File | Purpose |
|------|---------|
| `styles.css` | Shared styles (navbar, footer, base typography) — single source of truth |
| `about.html` | Reference for profile/bio pages with gradient hero header |
| `reads.html` | Reference for card grid layouts |
| `now.html` | Reference for gradient header with content sections |
| `claude-models.html` | Reference for data-heavy pages with unique accent colors |
| `year_in_review_2025.html` | Reference for stats/metrics pages with activity colors |
| `DESIGN.md` | This file - design system documentation |
| `.githooks/pre-commit` | Auto-bumps the "Built with Claude" footer date on each commit |

---

## Quick Reference: Page Patterns

| Page Type | Header Style | Content Style | Example |
|-----------|--------------|---------------|---------|
| Profile/Bio | Gradient coral hero | Experience cards, skills tags | `about.html` |
| Content List | Centered coral h1 | Card grid | `reads.html` |
| Dashboard | Centered coral h1 | Stats boxes, activity sections | `now.html` |
| Data/Tracker | Centered coral h1 | Model/activity cards with unique colors | `claude-models.html` |
| Year Review | Centered coral h1 | Stats grids, charts, highlights | `year_in_review_2025.html` |

---

## Info disclosure (i)

Explanatory prose (section descriptions, page intros, method and how-to-read text) sits behind a small circled "i" at the end of the heading it explains. The heading and its chart stay in view; the explanation opens directly below the heading and pushes content down. CSS is in `styles.css` (between the `info-disclosure` markers), behaviour in `info.js`, and all four pages use the same markup:

```html
<h2 class="section-title">SWE-bench <span class="info-tail">Pro&nbsp;<button type="button" class="info-btn" aria-expanded="false"
    aria-controls="info-swe-bench-pro" aria-label="About SWE-bench Pro"><span aria-hidden="true">i</span></button></span></h2>
<div class="info-panel" id="info-swe-bench-pro" hidden="until-found"><p>…</p></div>
```

- The `info-tail` span wraps the heading's last word and the button, so the icon never drops to a line of its own.
- Panels start closed and nothing is remembered between visits. The text stays in the DOM, opens for find-in-page, opens when a link targets the heading, and prints expanded.
- Stays visible, outside the panel: legends and provenance keys (hollow, diamond, large dot, white slash, dashed), freshness stamps, and any caveat a chart is misleading without. The caveat is one line in a `<p class="chart-caveat">` directly under the chart, above the legend; the full sentence goes in the panel. Keep legend labels to a few words and put the long form in the panel as a "Key." paragraph.
- A section has one place for words. The notes and source links written under a chart (`.benchmark-note`, `.benchmark-paper-links` inside `.benchmark-chart-container`) are moved at load into that section's panel, after the description, under a "Notes & sources" label (`.info-part`). Write them under the chart as before; `collapseChartNotes()` in `claude-models.html` does the move.
- On a centred page title, add `info-tail--hang` to the span and drop the `&nbsp;`: the button then hangs off the last word and the title stays centred.
- A page with its own palette sets `--info-accent`, `--info-muted`, `--info-ink`, `--info-bg`, `--info-card` and `--info-rule` (see `forecast/page_template.html`).

### Text-labelled disclosure

The (i) is for explanations. A secondary block of content (a table, a registry, an evidence list, a change log, an older estimate kept for comparison) folds behind a plain text label instead, using the same script and the same rules (closed by default, opens for find-in-page and for a link to anything inside it, prints expanded):

```html
<button type="button" class="more-btn" aria-expanded="false" aria-controls="more-x">Evidence on file (8)</button>
<div class="more-panel" id="more-x" hidden="until-found">…</div>
```

Say what is inside, with a count where there is one. Do not put an (i) inside a folded block: write the explanation as a visible note there, so nothing is more than one tap away. On the forecast page a stack of these sits in `.folds` / `.fold`.

---

## Forecast widget (`forecast-widget.html`)

A summary of `release-forecast.html` made to sit in an `<iframe>` inside a note (the Obsidian daily log), 360 to 720px wide. It is the one page with no navbar, no footer, no page card and no shadow: the background is transparent so the host note shows through, and the type is the system sans at 13px so it reads as part of the note. Everything is inline and the only requests are the site's own forecast files. Usage and snippets: `forecast/WIDGET.md`.

- **Content, top to bottom:** as-of date and model version; "Next most likely" in one line; one row per family (Opus, Sonnet, Haiku, Fable, Mythos) with the probability by each of the forecast's two checkpoints, the median date and the 80% window as a slim bar with a median tick on a shared time axis; one line for the voice model (rung A) with the "Full forecast →" link at its end.
- **Colour:** the forecast page's palette, copied inline (`--opus`, `--sonnet`, `--haiku`, `--fable`, `--mythos`, inks and rule, light and dark). Family names are text here, so on the light theme they are darkened (`color-mix` with 32% black) to stay readable; bars use the palette colour as is. No `color-scheme` is declared, which keeps the iframe transparent in a host of the other theme.
- **Numbers:** identical to the full page for the same snapshot. Same fields (`with_signals.by[checkpoint]`, `median`, `q10`–`q90`; voice `rungs.A.by[h].final`), same rounding, same date forms.
- **Query options:** `date=YYYY-MM-DD` (that day's snapshot from `forecast/history/`, else the newest one on or before it, with a line saying so; default is the latest), `theme=light|dark|auto` (default `auto`, which follows the operating system, not Obsidian), `voice=0` (hide the voice line), `compact=1` (rows only, no headline or bars).
- **Size:** iframe height 275 by default and 205 for `compact=1` (260 and 190 before the judgement row of 2026-12-01), at width 100% up to 720px. Any change must still fit those heights at 360px with no inner scrollbar.
- **Judgement overlays:** an active overlay (`forecast/data/overlays.json`) adds one smaller italic row marked "judgement" under its family's row, with a dashed 80% bar; never in place of the model's number. On the full page the same overlay is a dashed line in the family colour, a "judgement NN%" line with its own (i) on the family card, and an italic "judgement" row in the card's list.
- **Changes:** ▲/▼ with the point change is shown beside a probability that moved 3 points or more against the previous snapshot (from `forecast/forecast_log.csv`).
- **Failure:** one line of text and the link, never an empty box.

`forecast/tools/widget_md.py` prints the same content as a Markdown table for notes where an iframe does not render or a permanent copy is wanted.

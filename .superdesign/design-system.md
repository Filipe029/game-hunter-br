# Game Hunter BR — Design System

> Visual direction (decision P9): **"hunter / radar"**. Lime green on graphite, crosshair and radar details,
> the discount shown like a "target locked". Original identity: no references to third-party games, characters,
> logos or store branding (decision P2). Inspired by a dark interface style with a dot-grid overlay, adapted to a
> dense, data-heavy price-tracking product.

## Product context

Game Hunter BR is a responsive website (mobile-first, comfortable on desktop) that collects **every PC game deal**
from Steam, the stores covered by CheapShark (Epic Games Store, GOG, Fanatical, GreenManGaming, IndieGala…) and
limited-time free games (Epic and GamerPower). It keeps the **full price history** of each game.
Audience: Brazilian PC gamers hunting for the best price. All UI copy is in **Brazilian Portuguese (pt-BR)**.

### Jobs to be done
- "Show me what is on sale right now, the most popular first, and let me narrow it down fast."
- "Is this really a good price? Is it the lowest price ever?"
- "Which store has this game cheapest right now?"
- "What can I get for free today, and until when?"

### Key pages (stage 3)
1. **Listagem (home `/`)** — every active deal, **one card per game** (decision P8) showing the best price across
   stores in R$ and "+N lojas". Search, filters, sort, infinite scroll, cards ↔ compact list toggle.
2. **Página do jogo (`/jogo/[id]/[slug]`)** — cover, screenshot gallery, trailer, description, genres, platforms,
   Steam Deck compatibility, minimum PC requirements, Steam reviews; current price in **every store side by side**;
   **price-history chart per store** highlighting the all-time low and its date.
3. **Grátis agora (`/gratis`)** — every limited-time free game with its deadline ("termina em 2 dias").

### Data shown on a game card
- Cover image (wide 460×215 store header art; keep aspect ratio 2.14:1)
- Title (1–2 lines, ellipsis), type badge when DLC
- Discount % (the hero of the card — "target locked")
- Current best price in R$; original price struck through
- Store name of the best price, and "+N lojas" when more stores have it on sale
- Badges: **Menor preço histórico** (all-time low), **Nova** (seen first in the last 24 h),
  **Termina em breve** (ends in < 24 h), **Grátis** (price 0)
- Steam reviews: "92% positivas · 125.430 avaliações"
- Platform icons: Windows, Mac, Linux, Steam Deck (verified / playable)

### Filters (filter panel; a bottom-sheet drawer on mobile)
Store (multi-select checkboxes), minimum discount (slider, **default 21%**), maximum price in R$ (number),
type (jogo / DLC), minimum % positive reviews, minimum number of reviews, genre or tag (searchable chips),
platform (Windows, Mac, Linux, Steam Deck), toggles "Só menor preço histórico" and "Só ofertas novas".
Active filters appear as removable chips above the results, with "Limpar filtros".

### Sort options
Mais populares (default) · Maior desconto · Menor preço · Mais recentes · Termina primeiro.

## Brand

- Name: **Game Hunter BR**. Wordmark: "GAME HUNTER" in the display font, bold, tight tracking, with a small "BR"
  tag in lime. **Logo mark (chosen by the owner)**: a lime crosshair ring with 4 ticks and gaps, enclosing a bold
  chamfered **"G"** with a small lime **d-pad** inside — symbol only, never with baked-in text. Files:
  `.superdesign/brand/logo-marca.svg` (dark theme: off-white G `#E8EDE9`, lime `#B8F33A` ring/d-pad) and
  `.superdesign/brand/logo-marca-claro.svg` (light theme: graphite G `#121614`, green `#6DB31B` ring/d-pad).
  Flat vector, legible at 16px (favicon). Header: mark 32–36px + the HTML wordmark beside it.
- Personality: precise, fast, trustworthy, a bit of hunter swagger. Never cartoonish, never neon-overload.

## Color tokens

Two themes; **dark is the brand showcase, light must be equally polished**. Theme follows the system by default.
All text pairs meet **WCAG 2.1 AA** (4.5:1 body, 3:1 large text/UI).

| Token | Dark | Light | Use |
|---|---|---|---|
| `--bg` | `#0E1110` | `#F4F6F2` | page background (graphite / off-white) |
| `--surface` | `#161A18` | `#FFFFFF` | cards, panels |
| `--surface-2` | `#1E2421` | `#EBEFE8` | inputs, hover, chips |
| `--border` | `#2A312D` | `#D5DBD3` | 1px borders, dividers |
| `--text` | `#E8EDE9` | `#121614` | primary text |
| `--text-muted` | `#9AA59E` | `#56605A` | secondary text, labels |
| `--lime` | `#B8F33A` | `#B8F33A` | brand accent fills (discount badge, primary button, active states) |
| `--on-lime` | `#0E1110` | `#0E1110` | text on lime fills |
| `--lime-text` | `#C6FF4D` | `#3F6B00` | lime used as TEXT/icons (darker in light theme for contrast) |
| `--amber` | `#FFB020` | `#8A5A00` (text) / `#FFB020` (fill) | "Termina em breve", deadlines |
| `--cyan` | `#4FD1C5` | `#0F6E66` | "Nova" badge |
| `--danger` | `#FF6B4A` | `#B3261E` | errors |
| `--grid-dot` | `rgba(184,243,58,0.06)` | `rgba(18,22,20,0.06)` | radar dot-grid background overlay |

Rules: lime is the ONLY brand accent. No purple/blue gradients, no rainbow. Amber and cyan only for status badges.
Prices and discounts never rely on color alone (always text + %).

## Typography

- **Display / headings**: "Space Grotesk" 600–700, tight tracking (-0.02em). Page titles 28–40px.
- **UI / body**: "Inter" 400–600, 14–16px body, 12–13px labels.
- **Numbers (prices, discounts, counts, dates)**: "JetBrains Mono" 500–700 with tabular figures — the "instrument
  readout" feel of the hunter HUD.
- Small uppercase labels: Inter 11px, 600, letter-spacing 0.08em, `--text-muted`.

## Price format (rule RN11)
- BRL: `R$ 52,30` (comma decimals, dot thousands).
- USD source: `≈ R$ 52,30` with `(US$ 9.99)` in smaller muted text beside/below.
- Free: `Grátis` in lime-text, bold. Original price: struck-through, muted.
- Discount: `-75%` in JetBrains Mono bold on the lime "target" badge.

## Layout & spacing

- 4px base scale (4, 8, 12, 16, 24, 32, 48). Max content width 1280px. Card grid: 1 col (<480px), 2 cols (≥480),
  3 cols (≥900), 4 cols (≥1200); gap 16px.
- Desktop listing: left sticky filter sidebar 280px + results. Mobile: top bar with search, "Filtros" button that
  opens a bottom-sheet drawer, sort as a select.
- Header: logo left, search center (desktop), nav links "Ofertas" and "Grátis agora", theme toggle
  (claro / escuro / sistema) right.
- Radii: cards 14px, inputs/buttons 10px, badges 6px, chips full-pill.
- Borders over shadows: 1px `--border`; on hover the card border turns lime at 40% opacity and lifts 2px.

## Signature components

- **Target-locked discount badge**: `-75%` in mono bold, with 4 small **corner brackets** (crosshair corners)
  drawn around it — like a target lock. Placed over the top-left of the cover. **Its color heats up with the
  discount** (the bigger the discount, the "hotter" the target). The % text is always shown, so color is never the
  only signal:

  | Tier | Discount | Dark theme | Light theme | Brackets |
  |---|---|---|---|---|
  | Leve | 1–29% | `--surface-2` fill, `--text-muted` text, 1px `--border` | same | none |
  | Boa | 30–59% | `rgba(184,243,58,0.16)` fill, `--lime-text` text, 1px lime at 50% | `#E6F7C8` fill, `#3F6B00` text | thin, lime 50% |
  | Ótima | 60–79% | solid `--lime` fill, `--on-lime` text | same | solid lime |
  | Imperdível | 80–100% | solid `#D4FF5A` (hot lime) fill, `--on-lime` text, soft lime glow `0 0 18px rgba(184,243,58,0.45)` | solid `--lime` fill + 2px `#3F6B00` ring | thick lime brackets, slow 2.4s "lock-on" pulse (off with reduced motion) |

  The same tier color is reused wherever a discount appears (cards, compact list rows, store price rows on the
  game page).
- **Menor preço histórico badge**: lime-text on surface-2 with a small reticle icon and the text
  "Menor preço histórico".
- **Radar dot-grid**: subtle dot grid (24px) on the page background; a faint radar ring/sweep motif only in the
  header area and in empty/loading states — never behind dense text.
- **Store pill**: store name in a muted pill; the best-price store row is highlighted with a lime left border.
- **Price-history chart**: step lines per store (each store a distinct shade of lime/teal/amber/gray, with a
  legend), dashed horizontal line at the all-time low labeled "Menor: R$ 19,99 em 12/03/2026", tooltip with date,
  store, R$ price and discount.

## Motion

- 150–200ms ease `cubic-bezier(0.4,0,0.2,1)` for hover/focus; respect `prefers-reduced-motion`.
- Loading more results: a small radar sweep spinner + skeleton cards (shimmer).
- "Nova" badge dot: gentle 2s pulse.

## Accessibility (RNF04)
Visible focus ring (2px lime outline + 2px offset), full keyboard navigation (drawer traps focus, Esc closes),
labels on every input, alt text on covers (game title), touch targets ≥ 44px, color never the only signal.

## Out of scope for these designs
Login/account, wishlist buttons, "já tenho"/ocultar actions, English, notifications (later stages).

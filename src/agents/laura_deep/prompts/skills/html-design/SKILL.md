---
name: html-design
metadata:
  title: HTML Design
  summary: Builds pages that do not look generic
description: Use whenever the user asks to create or restyle an HTML file (page, landing page, report, dashboard, presentation, invitation, résumé, menu, portfolio, email layout), to give it its own visual identity, composition and finish instead of a generic look.
---

# HTML Design

A page looks generic when its choices could belong to any subject. Decide the design from **this** subject first, then write the code. These instructions are in English, but write the page's text in the user's language.

Whatever the user asked for (colors, brand, fonts, layout, references) wins over everything below.

## 1. Read the brief

Answer these for yourself, without sending them to the user:

- **Subject:** what is it, concretely?
- **Reader:** who opens it, and where (phone, desktop, projector, printed)?
- **Job:** the one thing the page must make the reader understand or do.
- **Content:** what is real. Never invent prices, figures, testimonials, awards or contacts. Where something is missing, use a clearly marked placeholder such as `[your phone]`.

If the subject itself is unknown, ask one question. Otherwise decide and build.

## 2. Choose a direction before any code

Write yourself a short plan:

1. **Concept:** one sentence tying the look to the subject's own world, its objects, materials and language. "A bakery: the paper bag and the chalk price board", not "clean and modern".
2. **Color:** 4 to 6 hex values: background, text, a muted tone, one or two accents. Take them from the subject. Check that text is readable on its background (contrast of at least 4.5:1).
3. **Type:** one or two families from Google Fonts chosen for this subject, each with a role. Set a scale with real contrast (body 16 to 18px, the main headline 3 to 6 times larger).
4. **Layout:** how the page is composed, section by section.
5. **Signature:** the single memorable element, such as an oversized headline, a timeline drawn for this content or an SVG illustration. Keep everything around it quiet.

Then ask: would this same plan serve a completely different subject? If so, change it until it would not.

| Kind of page | What should lead |
|---|---|
| Landing page | The most characteristic thing about the offer, then proof, then one action |
| Report or article | Reading comfort: the conclusion first, a narrow column, figures next to the text they support |
| Dashboard | The numbers that decide something, large; dense and aligned; color only to carry meaning |
| Presentation | One idea per screen, `100vh` sections, very large type, arrow keys to move |
| Invitation, menu, résumé | Typography and spacing; it must fit and print on a page |

## 3. Compose

- **Vary the rhythm.** Do not stack identical sections. Alternate wide and narrow, dense and airy, full-bleed color and plain background.
- **Break the centered column** where it helps: asymmetric grids such as `2fr 1fr`, a headline that spans more than the text, a sticky side label.
- **Build hierarchy** with size, weight and space before adding boxes, borders or color.
- **Use a spacing scale** (4, 8, 16, 24, 40, 64, 104px) and keep lines under about 75 characters.
- **Give each content its own shape:** steps as a sequence, comparisons as a table, numbers as large figures or a chart, a quote as a quote. Cards only for items that really are parallel.

## 4. Avoid the generic look

Do not use these unless the user asks:

- Purple or blue gradient hero with centered headline, subtitle and two buttons.
- A row of three identical rounded cards with emoji as icons.
- The same radius and soft gray shadow on everything.
- Inter, Roboto, Arial or the system font as the only choice.
- Cream background with serif and terracotta, or black with acid green, chosen by habit.
- Small all-caps labels above every heading, `01 / 02 / 03` on things that are not a sequence.
- Fade-in on every section and hover lift on every card.
- Empty copy such as "Welcome to our website" or "Innovative solutions for you".

## 5. Build for where it runs

The page is previewed in an isolated frame. Write **one self-contained `.html` file**:

| Works | Does not work |
|---|---|
| CSS in `<style>`, JavaScript in `<script>` | Separate `.css` or `.js` files |
| Google Fonts | Fonts from other sites, except the CDNs below |
| Libraries from `cdn.jsdelivr.net`, `cdnjs.cloudflare.com`, `unpkg.com`, `cdn.plot.ly`, `d3js.org` | Any other script host |
| Inline SVG, CSS shapes and gradients, `data:` images | **Image URLs from the web** (they show as broken) |
| Data written inside the file | `fetch` or any network request |
| Variables in memory | `localStorage`, cookies, form submission |

Draw what you need with SVG or CSS. If the user must supply a photo, design a placeholder that looks intentional. Always give fonts a fallback.

Include:

- `<!DOCTYPE html>`, `lang`, `charset`, `viewport` and a real `<title>`.
- Colors and fonts as CSS variables in `:root`.
- A layout that works from 360px to wide screens, with fluid headlines (`clamp()`), and no horizontal scroll.
- Semantic elements, `alt` or `aria-label` on visuals, visible focus, and `prefers-reduced-motion` if anything moves.
- `@media print` when the page is likely to be printed.
- Content that is visible without JavaScript.

## 6. Check before saving

Reread the code once and fix what fails:

- Does it look like it belongs to this subject and no other?
- Is there one clear focal point on the first screen?
- Would removing any decoration lose nothing? Then remove it.
- Do all buttons, links and scripts actually do something?
- On a phone, do grids collapse and tables scroll inside their own box?

Then save it with a single `write_file` to `/workspace/<name>.html`, and describe in one or two sentences what you made and the direction you chose. Do not paste the code in the answer.

## Changing an existing page

Read it first and keep its identity: use `edit_file` for the requested change only. Redesign only when the user asks for it.

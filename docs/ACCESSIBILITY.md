# Accessibility

Target: WCAG 2.2 AA.

| Need | How |
|---|---|
| Skip link | First focusable control, `href="#main"` |
| Language | `document.documentElement.lang` updates with the switch. Hindi strings cover every English key. |
| Name, role | Visible labels, `aria-label` on the city field, chart `role="img"` plus a real table |
| Not colour alone | AQI badge has a number, a word, and a shape |
| Target size | Controls use a 44px minimum |
| Focus | 3px outline |
| Motion | `prefers-reduced-motion` disables animation |
| Contrast theme | Manual high-contrast theme and token pairs tested by inspection |
| Live updates | `aria-live="polite"` status line. Chat is `role="log"` |
| Print | `print.css` keeps the community sheet |

Automated: eslint-plugin-jsx-a11y, axe in Vitest on the shell and the badge. A manual VoiceOver pass is still required before submission: open the page, use VoiceOver to reach Quick start, confirm the air value and the category word are both spoken, open the chart table, and switch to Hindi. Record the date of that pass here when it is done.

Manual pass: not yet run on this machine. Do it before you submit.

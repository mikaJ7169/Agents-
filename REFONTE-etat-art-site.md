# Rapport — état de l'art & refonte de `test-site/`

Branche : `etat-art-site/test-site-defauts` (base : `test/site-defauts` @ ee32524). La branche par défaut n'a pas été modifiée.

## 1. Sites de référence étudiés et méthodes retenues

1. **GOV.UK Design System** — https://design-system.service.gov.uk/styles/type-scale/ et https://design-system.service.gov.uk/styles/spacing/
   - Échelle typographique où chaque couple taille/interligne est un multiple de 5 px ; interligne du texte courant ≥ 1.5.
   - Échelle d'espacement régulière (base 5/8 px) appliquée à tous les composants.
2. **Stripe** — https://stripe.com (tokens documentés sur https://designmd.cc/benchmarks/stripe)
   - Une seule famille de caractères pour tous les rôles, poids limités (300–400) pour les titres, letter-spacing négatif sur les grands titres.
   - Hiérarchie par la taille et l'espace, pas par la couleur : texte principal en encre profonde (#061b31), jamais noir pur.
3. **Linear** — https://linear.app (tokens sur https://designmd.cc/benchmarks/linear et https://getdesign.md/linear.app/design-md)
   - Espacement sur incréments de 4 px, surfaces quasi noires natives en dark mode, bordures très fines (hairline).
   - Contraste texte/fond élevé (#f7f8f8 sur #08090a) ; un seul accent de marque utilisé avec parcimonie.
4. **Apple** — https://www.apple.com (analyse sur https://designmd.cc/benchmarks/apple)
   - Hiérarchie par une seule famille (SF Pro) avec deux graisses (regular/semibold), un seul "moment typographique fort" par page, grands espaces autour de l'image produit.
   - Cibles tactiles ≥ 44 px, espacement minimum de 16 px entre éléments interactifs, pas de texte posé sur une image sans fond de protection.
5. **WCAG 2.1** — https://www.w3.org/TR/WCAG21/ (1.4.3 contraste ≥ 4.5:1, 2.4.7 focus visible) et mesure de lecture idéale ~66 caractères (https://en.wikipedia.org/wiki/Line_length, guide Codex Wikimedia https://doc.wikimedia.org/codex/latest/style-guide/typography.html : ≤ 75 caractères).

## 2. Écarts constatés sur `test-site/` (branche `test/site-defauts`)

| # | Écart | Conséquence |
|---|-------|-------------|
| 1 | Image `images/photo.jpg` inexistante dans le dépôt | Image cassée (icône alt) à l'affichage |
| 2 | Pas de `<meta name="viewport">` | Rendu mobile en largeur 980 px puis dézoomé, illisible sur téléphone |
| 3 | `line-height: 1.05` sur le paragraphe | Texte collé, illisible (WCAG 1.4.12 exige de supporter 1.5×) |
| 4 | `max-width: 300px` sur le paragraphe | Colonne trop étroite (~30 caractères), rythme de lecture cassé |
| 5 | Légende en `position: absolute` posée sur l'image, `color: black` sans fond | Contraste non garanti sur l'image (WCAG 1.4.3), illisible |
| 6 | Image `width: 300px` dans un conteneur `height: 200px` en absolute | Débordement/rognotage, pas de ratio préservé, pas de `max-width: 100%` |
| 7 | `font-family: sans-serif` générique, pas d'échelle de tailles | Pas de hiérarchie typographique |
| 8 | Structure non sémantique (`<div class="hero">`, pas de header/main/footer, pas de `<figure>/<figcaption>`) | Mauvaise navigation clavier/lecteur d'écran, pas de lien d'évitement |
| 9 | `.fixe` en `<div>` non focusable, fond `gold` sans état focus | Inaccessible au clavier (WCAG 2.4.7), aucun état hover/focus |
| 10 | Aucun style `:focus-visible`, aucune gestion dark mode, aucun `prefers-reduced-motion` | Accessibilité et confort réduits |
| 11 | Pas d'attributs `width/height` sur l'image | Saut de mise en page (CLS) au chargement |

## 3. Refonte appliquée

- **Structure sémantique** : `header` + `nav` (avec `aria-current`), `main#contenu`, `figure/figcaption` pour le hero, `footer`, lien d'évitement « Aller au contenu ».
- **Métadonnées** : `viewport`, `description`, `width/height` sur l'image (anti-CLS).
- **Identité visuelle propre** : papier chaud (#f7f4ee) + encre #211d19 + un seul accent terracotta (#a03d1e) ; titres en serif (Iowan/Palatino/Georgia), corps en system-ui ; échelle fluide `clamp()`, espacements sur rythme 8 px, conteneur `68ch`.
- **Lisibilité** : interligne 1.6, mesure `62ch`, légende placée **sous** l'image avec filet accent (jamais superposée).
- **Hero** : image responsive `width: 100%`, ratio 16/9 en `aspect-ratio` + `object-fit: cover`, bordure hairline, coins 10px. Asset remplacé par `images/photo.svg` (l'ancien `photo.jpg` n'existait pas dans le dépôt).
- **Bouton flottant** : conservé en `position: fixed` mais devenu un vrai lien interactif, pilule terracotta avec ombre, états hover/active, **focus visible** 3 px (WCAG 2.4.7) ; marge de pied de page pour ne jamais le recouvrir.
- **Responsive** : `meta viewport` + largeurs fluides ; testé à 1440 / 768 / 390 px.
- **Dark mode** : palette sombre native via `prefers-color-scheme` (méthode Linear), `prefers-reduced-motion` respecté.
- **Anti « look IA »** : aucun dégradé, aucun glassmorphism, pas de grille de cartes, pas d'emoji, microcopy conservé tel quel, tons directs.

## 4. Captures

Captures avant/après réalisées en local (Chromium headless, 1440/768/390 px) : `avant-*.png` (image cassée, interligne collé, bouton jaune brut) vs `après-*.png` (hiérarchie claire, légende sous l'image, bouton pilule accessible).

## 5. Suite

L'agent « verification-site » fera ensuite la vérification visuelle de cette branche.

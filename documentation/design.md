# D\*CODE --- Design System

**Version:** 1.0\
**Last updated:** 27 December 2026

## 1. Design principles

D\*CODE should feel like a focused technical workspace rather than a
generic form page.

-   **Clarity:** prioritise readable analysis and explanations.
-   **Visual hierarchy:** distinguish navigation, code input, summary
    insights, detailed sections, and export actions.
-   **Technical identity:** use subtle code, neural-network, and
    circuit-inspired visual motifs.
-   **Consistency:** reuse colours, spacing, borders, buttons, and card
    patterns.
-   **Feedback:** clearly show loading, success, error, selected, and
    disabled states.
-   **Restraint:** use bright accent colours selectively so that reports
    remain comfortable to read.

## 2. Colour palette

The established palette is based on a 60/30/10 balance.

  Role                      Colour        Hex
  ------------------------- ------------- -----------
  Primary dark / graphite   Graphite      `#252525`
  Secondary light neutral   Silver Mist   `#D9DDE2`
  Accent                    Hyper Pink    `#FF2E93`
  Supporting text           Muted grey    `#A9ADB4`

Guidance: - Use Graphite for the main dark interface surfaces. - Use
Silver Mist for primary text and light contrast. - Use Hyper Pink for
selected navigation, key actions, highlights, and small emphasis
details. - Use muted grey for secondary descriptions and metadata. -
Check contrast whenever text is placed over gradients or decorative
backgrounds.

## 3. Typography

The current interface uses a clean sans-serif visual style.

Guidance: - Use clear, modern sans-serif typography for headings,
navigation, labels, and body text. - Use a monospaced font for Python
source code and code-related snippets. - Keep paragraph line lengths
comfortable for reading. - Use consistent heading levels and avoid using
colour alone to communicate meaning.

The exact font-family declarations should be confirmed from the current
`App.css` before standardising or replacing them.

## 4. UI components

### Landing page

-   D\*CODE logo and navigation.
-   Hero heading and product description.
-   Code-intelligence visual with subtle glow/orbit/node elements.
-   Feature summary and footer.

### Workspace shell

-   Left sidebar with Code Analysis, My Reports, and History.
-   Main content area with top bar and engine status.
-   Selected navigation state.

### Code editor card

-   Section heading and Python language badge.
-   Editor toolbar and Python textarea.
-   Line count and clear action.
-   Analyse button with loading state and error/success feedback.

### Analysis summary

-   Insight cards for analyzer count, objects, mutations, and duration.
-   Complexity highlight.
-   Detailed report accordion.

### Report content

-   Thirteen numbered report sections.
-   Paragraph, subheading, list, and image content types.
-   CFG image containers with readable labels.

### PDF export

-   Separate export panel.
-   View PDF and Download PDF actions.
-   Shared loading state and visible error message.

### Future My Reports and History

-   Reuse the existing card and typography system.
-   Provide clear empty states.
-   Show report name, date, and relevant summary information.
-   Make reopen and delete actions understandable and deliberate.

## 5. Interaction principles

-   Buttons should communicate what action will occur.
-   Disable duplicate submissions while a request is running.
-   Show errors near the action or content they relate to.
-   Keep navigation state visually clear.
-   Do not remove the current analysis result unexpectedly during
    unrelated navigation.
-   Confirm destructive actions such as deleting a saved report.

## 6. Responsive behaviour

The interface should remain usable at narrower widths: - Allow
sidebar/navigation adaptation. - Stack insight cards when horizontal
space is limited. - Allow editor and report content to use available
width. - Keep PDF actions accessible without horizontal overflow. -
Scale CFG images to the report container while preserving aspect ratio.

## 7. Asset guidance

-   Use the existing D\*CODE logo asset in the frontend public assets.
-   Confirm the exact asset filename in `frontend/public/`; the current
    JSX references `/dcode-logo.png.png`, so verify the real filename
    before renaming anything.
-   Keep decorative backgrounds subtle enough not to compete with code
    and report text.

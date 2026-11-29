# Auth gate observations (partial)

- Observed at: 2026-11-29 (Asia/Shanghai). UTC capture start: 2026-11-28T17:27:38Z.
- Method: visible Cursor browser. No credentials recorded.
- Evidence type: direct observation unless marked INFERENCE.

## Requested URL

- Navigated to `https://app.tryditto.com/onboarding`.
- Observed redirect to `https://app.tryditto.com/login?redirect=%2Fonboarding`.
- Screenshot: `screenshots/00-login-gate.png`.

## Login card (observed)

- Heading: Login
- Brand: Ditto
- Input: textbox, accessible name "Email or phone number", placeholder "email or phone number", focused on arrival.
- Actions: Continue; Continue with Google; Continue with Microsoft; back button (unlabeled circle).
- Footer: "Don't have an account? Sign up"
- Separator: "or"
- Required / skip / selection limits: not exercised. Continue was not clicked.

## Sign up card (observed)

- Clicked Sign up. URL became `https://app.tryditto.com/signup?redirect=%2Fonboarding`.
- Heading: Sign up
- Input: `input type=email`, id `emailOrPhone`, placeholder "school email", autocomplete email, inputmode email, required attribute false.
- Primary button visible text: "Continue with School Email"
- Also visible: Continue with Google; Continue with Microsoft; back button id `login-back-button`; "Already have an account? Log in" (button id `login-mode-toggle`).
- Continue with School Email was not clicked by the researcher.

## Transient phone-verification modal (observed, then gone)

- A modal appeared and was captured as `screenshots/01-signup-text-ditto-modal.png`.
- Visible copy:
  - "text ditto to continue"
  - "messages should open with your code. if it didn't, tap below."
  - button: "open messages"
  - button: "i'm a student, use my school email"
  - close control
- A later read of `document.body.innerText` no longer included this modal. The signup school-email form was visible again.
- "open messages" was not clicked. The student-email branch inside this modal was not clicked.
- INFERENCE: this modal is a phone-code gate. Not confirmed by a controlled click, because an address was already present in the field and verification must stay manual.

## Stop condition

- Onboarding cards behind authentication were not reached in this pass.
- A later screenshot contained an email address and was deleted. It is not stored in this folder.
- Next step requires the account holder to finish login or verification in the open browser, then resume card-by-card capture before any final submit.

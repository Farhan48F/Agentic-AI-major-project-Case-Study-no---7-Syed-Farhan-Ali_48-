# Deliverable 3 – Half-page comparison note (Swar vs Amazon Alexa)

*Case Study 7 – Swarnim Bank · Agentic AI Foundations · MCA 2026-28, Semester 1*

## 7. Comparison note to Swarnim Bank (half page)

**To:** Head of Digital Banking, Swarnim Bank · **Subject:** Is Swar ready for Marathi and Tamil?

Swar is not yet ready to expand. It completed 4 of 8 logged tasks (50%), and two failures moved money or changed card status without the customer's confirmation: the wrong card was blocked (U3), and the full outstanding was paid instead of the minimum due (U7). Its stored state was also incomplete (U3) or out of date (U5).

Alexa shows what Swar is missing. Its customers can turn voice purchasing off, require a 4-digit voice code, or allow only recognised voices, and Alexa+ confirms booking details before it books. Amazon's rules for banking add-ons go further: a voice PIN for sensitive functions, no new payees by voice, and every transaction confirmed by voice and in writing. Swar's voice-print check is strong (U8), but it has none of these action-level gates.

Marathi and Tamil will add speech-recognition and intent errors like U4, so these gates matter more after expansion. Before rollout, we recommend:

1. Read back and confirm every transfer, payment and card block; keep balance and rate queries one-shot.
2. Check cards, payees and dues first, and ask when more than one matches.
3. Do exactly what the customer says; offer a better option only as a tip.
4. Fetch rates live and state the effective date.
5. Add refund intents, ask when unsure, and retrain on each new language.

Expand only when a 500-interaction test per language shows at least 95% task success and zero unconfirmed financial actions.

---

## Supporting table: Alexa vs Swar on autonomy and action risk (Task 7.5)

| Aspect | Swar (Swarnim Bank) | Alexa / Alexa+ (Amazon documentation) |
| --- | --- | --- |
| Range of actions | Narrow: balance, transfers to saved payees, card block, reminders, product FAQs. | Wide: shopping, smart home, bookings, rides and tickets through partner services. |
| Autonomy | One-shot actions; acted without confirmation in U3 and U7. | Higher: Alexa+ plans multi-step bookings, but confirms the booking details before it books. |
| Money at risk per action | High: direct debits from a bank account (Rs 5,000 in U2; the full card outstanding in U7). | Moderate: a product order, ride or booking; an order can be cancelled by saying "cancel my order". |
| Identity check | Voice-print on every request (U1, U8). | Optional: purchases can be limited to recognised voices (Voice ID). |
| Gate on purchases and payments | None observed for card block or card payment. | Voice purchasing can be turned off, or protected by a 4-digit voice code. |
| Gate on physical security | – | "Unlock by voice" must be switched on and needs a 4-digit code. |
| Rules for banking actions | No written rules. | Amazon's Alexa+ add-on policy: 4-digit voice PIN for sensitive functions, new payees and payment methods blocked, every transaction confirmed by voice and in writing. |
| Choosing for the customer | Substituted its own "better" choice (U7). | The same policy rejects financial add-ons that present one financial course of action as preferred. |
| Biggest risk | A wrong financial action with real money and regulatory impact. | Unintended purchases by other voices; privacy of in-home audio. |

Sources (all published by Amazon): [Require a Voice Code for Purchases with Alexa](https://www.amazon.com/gp/help/customer/display.html?nodeId=GAA2RYUEDNT5ZSNK), [Manage an Alexa Voice ID for Purchases](https://www.amazon.com/gp/help/customer/display.html?nodeId=GKW8N2S4UQ2SAEBL), [Turn Alexa Voice Purchasing On or Off](https://www.amazon.com/gp/help/customer/display.html?nodeId=GPUCQ6PMPMENG8FA), [Place Orders with Alexa](https://www.amazon.com/gp/help/customer/display.html?nodeId=201807210), [How to Book Local Services with Alexa+](https://www.amazon.com/gp/help/customer/display.html?nodeId=TW5iNz0g81SxJVm77q), [Alexa+ add-on Policy Requirements](https://developer.amazon.com/docs/alexaplus/add-ons/policy-requirements.html), [Key by Amazon Alexa skill](https://www.amazon.com/Amazon-Key/dp/B075LY9H6H).

**Lesson for Swar.** Alexa scales its safeguards to the risk of the action: reads run at once, purchases can need a voice code, unlocking always needs one, and Amazon's own rules for banking add-ons demand a PIN plus voice and written confirmation. Swar's actions are higher-risk than most of Alexa's, yet in U3 and U7 it applied no confirmation at all.

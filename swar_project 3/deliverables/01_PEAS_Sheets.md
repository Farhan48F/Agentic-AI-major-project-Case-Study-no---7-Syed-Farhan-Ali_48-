# Deliverable 1 – PEAS sheets: Swar and Amazon Alexa

*Case Study 7 – Swarnim Bank · Agentic AI Foundations · MCA 2026-28, Semester 1*

## 2. Task 7.1 – PEAS description of Swar

Swar's performance should be judged first on safety of money-moving actions, then on task success, then on speed and convenience.

| PEAS element | Description for Swar |
| --- | --- |
| **Performance measure** | (1) Task success rate: share of requests completed exactly as the customer intended (target ≥ 95%). (2) Intent-recognition accuracy across Hindi, English and code-mixed speech (target ≥ 95%). (3) Wrong-action rate on financial actions (transfers, payments, card blocks) – target 0 per 10,000. (4) Fraud / false-acceptance rate of voice-print – target < 0.01%; false-rejection < 3%. (5) Freshness of product information: rates no older than the bank's last published update (0 stale answers). (6) Average turns and seconds per completed task. (7) Customer satisfaction (CSAT) and complaint rate per 1,000 sessions. (8) Regulatory compliance: every debit logged, authenticated and reversible within policy. |
| **Environment** | Customer's phone and mobile app; the physical room (background noise, TVs, other people); the customer's speech in Hindi, English and Hinglish; core banking system (accounts, balances, cards, payees, loans/credit cards); payment rails (IMPS/NEFT/UPI); product-rate database / CMS; reminder & notification service; bank policies and RBI rules. |
| **Actuators** | Text-to-speech voice replies; on-screen text and cards; API calls that transfer money, pay bills, block cards, create reminders; push notifications / SMS; clarification questions; hand-off to a human agent or branch. |
| **Sensors** | Microphone audio stream; wake-word detector; speech-to-text (ASR) with language ID; voice-print (speaker verification); app session and device data (logged-in user, device binding, location, time); API responses from core banking (balances, payees, cards, due amounts); product-rate source; calendar/clock for reminders. |

## Task 7.5 – PEAS description of Amazon Alexa / Alexa+

Alexa is the chosen assistant because, like Swar, it takes real-world actions by voice (purchases, unlocking doors, bookings), and Amazon documents how it guards those actions. Alexa has more autonomy than Swar but gates its riskiest actions with explicit codes, which is the step Swar is missing.

**PEAS description of Alexa / Alexa+**

| PEAS element | Description for Alexa |
| --- | --- |
| **Performance measure** | Correct intent and task completion; response latency; accuracy of answers; no unintended purchases or unlocks; personalisation quality (Alexa+ remembers preferences); customer engagement and satisfaction; privacy of household audio. |
| **Environment** | Homes and cars with Echo devices and the Alexa app; multiple household members, children and guests; background noise and media; smart-home devices (lights, locks, cameras); Amazon shopping account; third-party services such as Uber, OpenTable, Ticketmaster, Thumbtack and, announced for 2026, Expedia, Yelp, Angi and Square. |
| **Actuators** | Speech output; Echo Show screen; smart-home commands (lights, thermostats, locks); placing Amazon orders; API calls to partner services to book, reserve or order; navigating websites to complete tasks (Alexa+); sending messages and reminders. |
| **Sensors** | Far-field microphone array and wake-word detector; speech recognition; Voice ID (recognised household voices); camera on some Echo Show models; device and smart-home status feeds; account, calendar and preference memory; partner-API responses. |

Sources for this table: [Amazon – Introducing Alexa+](https://aboutamazon.com/news/devices/new-alexa-tech-generative-artificial-intelligence), [Amazon developer blog – Alexa AI Action SDK](https://developer.amazon.com/en-US/blogs/alexa/alexa-skills-kit/2025/02/new-alexa-announce-blog), [Amazon – Expedia, Yelp, Angi and Square for Alexa+](https://www.aboutamazon.com/news/devices/alexa-plus-voice-booking-integrations).


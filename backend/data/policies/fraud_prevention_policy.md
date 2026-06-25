# Fraud Prevention and Abuse Policy

## Policy ID: POL-FRD-012

## Purpose
Protect the business from fraudulent refund claims while ensuring legitimate customers are not unfairly denied.

## Red Flags
- Multiple refund claims from same customer within 30 days (3+ claims)
- Same evidence image hash across different order IDs
- Claim filed before delivery date
- High-value claim (₹50,000+) with first-time account
- VPN/proxy detected during evidence upload from different country than shipping address
- Serial returner: >50% order refund rate over 6 months

## Automatic Holds
Orders matching 2+ red flags are placed on **manual review hold** — agent cannot auto-approve.

## Account Actions
| Violations | Action |
|------------|--------|
| 1st confirmed fraud | Warning + claim denial |
| 2nd confirmed fraud | 90-day refund suspension |
| 3rd confirmed fraud | Permanent account ban |

## Legitimate Customer Protection
- False fraud flags can be cleared by senior agent with note
- Premium members get one automatic fraud review bypass per year
- Customer can appeal denial within 14 days

## Agent Protocol
1. Never accuse customer of fraud in communication
2. Use neutral language: "We need additional verification"
3. Log fraud indicators in internal notes only
4. Escalate to fraud team if score > threshold

## Evidence Integrity
All uploaded files scanned for duplicates against fraud database before approval.

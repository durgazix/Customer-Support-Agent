# Refund Window and Expiry Policy

## Policy ID: POL-WIN-010

## Standard Refund Window
All physical product refund requests must be initiated within **15 calendar days** from the recorded delivery date.

## Premium Extended Window
Premium members: **20 calendar days** from delivery date.

## How Window Is Calculated
```
Days Since Delivery = Today - Delivery Date
Eligible if Days Since Delivery <= Window (15 or 20)
```

## Window Start Date
- Count begins on **delivery date**, not purchase or ship date
- If delivery date unknown, use purchase date + estimated delivery time + 7 days
- International orders: window starts on customs clearance date

## Expired Window Outcomes
- Claims filed after window expiry: **Automatic denial**
- Reason code: "Expired Refund Window"
- No exceptions for Standard members
- Premium members: one 3-day grace period per year (requires manager approval)

## Early Claim Handling
Claims filed before delivery (pre-delivery cancellation) follow cancellation policy, not refund window policy.

## Modifiable Settings
Administrators can adjust window via environment configuration:
- `REFUND_WINDOW_DAYS=15` (Standard)
- `PREMIUM_EXTRA_DAYS=5` (Premium bonus)

## Agent Checklist
1. Lookup delivery date from CRM
2. Calculate days elapsed
3. Check membership tier
4. Log "Refund Window Valid" or "Refund Window Expired"

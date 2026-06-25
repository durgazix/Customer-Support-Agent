# Evidence Requirements Policy

## Policy ID: POL-EVD-009

## Overview
Different refund claim types require different levels of proof. Agents must verify evidence before approving eligible claims.

## Evidence Matrix

| Claim Type | Photo | Video | Document | Order Verify |
|------------|-------|-------|----------|--------------|
| Damaged Product | Required | Recommended | Optional | Required |
| Wrong Product | Required | Optional | Optional | Required |
| Missing Item | Optional | Recommended | Delivery proof | Required |
| Defective Product | Optional | Recommended | Troubleshooting log | Required |
| Late Delivery | Not required | Not required | Tracking screenshot | Auto-verified |
| Changed Mind | N/A | N/A | N/A | Denied |
| Digital Product | N/A | N/A | Access logs | System check |

## Upload Specifications
- Accepted formats: JPG, PNG, PDF, MP4, WEBM
- Maximum file size: 25 MB per file
- Maximum files per claim: 10
- Evidence must be uploaded before agent decision for damage claims

## Evidence Validation Rules
1. Images must clearly show the product and issue
2. Metadata/timestamps checked when available
3. Stock photos or internet images are rejected (fraud flag)
4. Evidence uploaded after claim denial does not reopen case automatically

## Insufficient Evidence Outcome
- Damage claims without photos: **Automatic denial**
- Wrong product without SKU photo: claim held pending upload (48-hour deadline)
- Agent must log "Evidence Required" or "Evidence Verified" in reasoning chain

## Fraud Indicators
- Same damage photo used across multiple order IDs
- Evidence timestamp predates delivery date
- AI-detected manipulated images → escalate to fraud team

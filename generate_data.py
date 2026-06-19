import os
import sys

def create_api_troubleshooting():
    content = """# API Troubleshooting Knowledge Base

## ARTICLE 1: Authentication & Bearer Token Usage
**ID**: KB-API-001
**Category**: API Integration
**Details**:
All requests to our production API must include a valid Bearer Token in the authorization header.
The format of the header must be:
`Authorization: Bearer YOUR_API_KEY`
Ensure there is a single space between 'Bearer' and the token.

## ARTICLE 2: Resolving 401 Unauthorized Errors
**ID**: KB-API-002
**Category**: Security & Access
**Details**:
If you receive a `401 Unauthorized` response, check the following:
1. Verify that your API key is correct and active in the developer console.
2. Confirm the header name is spelled exactly as `Authorization`.
3. Check if your API key has expired. Standard developer keys expire after 365 days.
4. Ensure you are not mixing Sandbox keys with the Production environment endpoint.

## ARTICLE 3: API Rate Limits and 429 Too Many Requests
**ID**: KB-API-003
**Category**: Performance
**Details**:
Our API enforces a rate limit of 60 requests per minute per IP address for standard plans.
If you exceed this, the API returns a `429 Too Many Requests` error.
To handle this, implement exponential backoff with jitter in your application.
For higher limits, upgrade to the Enterprise plan.

## ARTICLE 4: Database Integration Guidelines
**ID**: KB-API-004
**Category**: Database
**Details**:
When integrating our Webhook events with your local database (PostgreSQL, MySQL, SQLite):
1. Always parse the webhook payload JSON and validate the signature header `X-Webhook-Signature`.
2. Do not block the webhook response; process the event asynchronously using a task queue like Celery or Redis.
3. If database lock errors occur, verify that your pool size is set to at least 20 connections.

## ARTICLE 5: System Health Check and Status Code Meanings
**ID**: KB-API-005
**Category**: Health Checks
**Details**:
- `200 OK`: Request succeeded.
- `400 Bad Request`: Missing query parameters or malformed JSON payload.
- `403 Forbidden`: Valid key but lacks permissions for the specific resource.
- `404 Not Found`: Endpoint or resource ID does not exist.
- `500 Internal Error`: System issue. Check our status page at status.example.com.
"""
    os.makedirs("data", exist_ok=True)
    with open(os.path.join("data", "api_troubleshooting.md"), "w", encoding="utf-8") as f:
        f.write(content)
    print("Created data/api_troubleshooting.md")

def create_billing_policy():
    content = """BILLING POLICY & INVOICING GUIDE

ARTICLE 1: Refund Policy and Guidelines
ID: KB-BILL-001
Category: Refunds
Details:
Our customer refund policy allows users to request a full refund within 14 days of their initial subscription purchase. After 14 days, refunds are not issued, but you can cancel your subscription to prevent future renewals. Refunds take between 5 to 10 business days to appear on your bank statement.

ARTICLE 2: Subscription Tiers and Pricing
ID: KB-BILL-002
Category: Tiers
Details:
We offer three distinct plans:
1. Free Plan: $0/month. Includes 100 API calls/day, basic support.
2. Pro Plan: $29/month. Includes 50,000 API calls/day, priority email support, 2 users.
3. Enterprise Plan: $299/month. Includes unlimited API calls, dedicated account manager, SLA uptime guarantees.

ARTICLE 3: Downloading and Accessing Invoices
ID: KB-BILL-003
Category: Invoicing
Details:
To download past invoices:
1. Log into your dashboard.
2. Click on Settings in the left navigation sidebar.
3. Select the 'Billing & Invoices' tab.
4. Under 'Invoice History', click the 'Download PDF' button next to the invoice date.

ARTICLE 4: Resolving Duplicate Billing Charges
ID: KB-BILL-004
Category: Billing Errors
Details:
Duplicate charges can occur if you click the submit button multiple times during checkout or if your session times out. If you notice duplicate charges on your credit card statement:
1. Retrieve the Invoice IDs from your billing settings.
2. Verify if the charges are 'Pending' or 'Cleared'. Pending charges usually clear automatically within 48 hours.
3. Contact customer support with the Invoice IDs for immediate reversal if they clear.

ARTICLE 5: Updating Payment Information
ID: KB-BILL-005
Category: Payments
Details:
To update credit cards or payment methods:
Go to Settings -> Billing -> Payment Methods. Click 'Add Card', enter details, and select 'Set as Default'. We support Visa, Mastercard, American Express, and PayPal.
"""
    os.makedirs("data", exist_ok=True)
    with open(os.path.join("data", "billing_policy.txt"), "w", encoding="utf-8") as f:
        f.write(content)
    print("Created data/billing_policy.txt")

def create_password_reset_pdf():
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors
    except ImportError:
        print("Error: reportlab library not found. Please install it before running this script.")
        sys.exit(1)

    pdf_path = os.path.join("data", "password_reset_guide.pdf")
    os.makedirs("data", exist_ok=True)

    doc = SimpleDocTemplate(pdf_path, pagesize=letter,
                            rightMargin=54, leftMargin=54,
                            topMargin=54, bottomMargin=54)
    story = []
    styles = getSampleStyleSheet()

    # Define custom styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=24,
        leading=28,
        textColor=colors.HexColor('#1A365D'),
        spaceAfter=15
    )
    
    heading_style = ParagraphStyle(
        'DocHeading',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=14,
        leading=18,
        textColor=colors.HexColor('#2B6CB0'),
        spaceBefore=12,
        spaceAfter=6
    )

    body_style = ParagraphStyle(
        'DocBody',
        parent=styles['BodyText'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#2D3748'),
        spaceAfter=10
    )

    story.append(Paragraph("Password Recovery and Session Security Guide", title_style))
    story.append(Spacer(1, 10))

    story.append(Paragraph("SECTION 1: Password Strength Requirements", heading_style))
    story.append(Paragraph(
        "To ensure account safety, passwords must meet the following criteria:<br/>"
        "• Minimum length of 12 characters.<br/>"
        "• At least one uppercase letter (A-Z).<br/>"
        "• At least one lowercase letter (a-z).<br/>"
        "• At least one number (0-9).<br/>"
        "• At least one special character (e.g., !, @, #, $, %, ^, *).",
        body_style
    ))

    story.append(Paragraph("SECTION 2: How to Recover a Forgotten Password", heading_style))
    story.append(Paragraph(
        "If you have forgotten your password, follow these instructions:<br/>"
        "1. Go to the login page and click the 'Forgot Password' link.<br/>"
        "2. Enter your registered account email address.<br/>"
        "3. An email containing a secure password reset link will be sent within 2 minutes.<br/>"
        "4. Click the link inside the email. This link is valid for exactly 15 minutes for security reasons.<br/>"
        "5. Enter and confirm your new password, then click 'Update Password'.",
        body_style
    ))

    story.append(Paragraph("SECTION 3: Enabling Two-Factor Authentication (2FA)", heading_style))
    story.append(Paragraph(
        "We support Two-Factor Authentication (2FA) via authenticator apps:<br/>"
        "1. Go to Settings -> Security -> Two-Factor Authentication.<br/>"
        "2. Scan the QR code displayed on screen using Google Authenticator, Authy, or Duo.<br/>"
        "3. Enter the 6-digit confirmation code displayed in your app to activate 2FA.<br/>"
        "4. Save your emergency backup recovery codes in a secure location.",
        body_style
    ))

    story.append(Paragraph("SECTION 4: Active Session Management and Expiration", heading_style))
    story.append(Paragraph(
        "For security, active sessions behave according to the following rules:<br/>"
        "• Inactivity Timeout: Sessions automatically expire after 30 minutes of idle time.<br/>"
        "• Max Session Duration: Sessions are terminated after 12 hours of continuous use.<br/>"
        "• Password Change: Updating your password immediately terminates all other active sessions across all devices.",
        body_style
    ))

    doc.build(story)
    print(f"Created {pdf_path}")

if __name__ == "__main__":
    create_api_troubleshooting()
    create_billing_policy()
    create_password_reset_pdf()

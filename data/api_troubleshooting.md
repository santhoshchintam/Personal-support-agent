# API Troubleshooting Knowledge Base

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

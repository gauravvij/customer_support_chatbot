"""
Generate sample company documentation for TechFlow Solutions.
"""
from pathlib import Path
from config import SAMPLE_DATA_DIR


SAMPLE_DOCUMENTS = {
    "company_overview.md": """# TechFlow Solutions - Company Overview

## About Us
TechFlow Solutions is a leading provider of cloud-based workflow automation and collaboration tools founded in 2018. We help businesses streamline their operations and boost productivity through intelligent automation.

## Mission Statement
To empower organizations of all sizes with accessible, powerful workflow automation that adapts to their unique needs.

## Core Products
1. **FlowSync** - Real-time collaboration platform
2. **AutoTask** - Intelligent task automation engine
3. **DataBridge** - Secure data integration service
4. **TeamHub** - Centralized team management dashboard

## Contact Information
- **Support Email**: support@techflowsolutions.com
- **Sales Email**: sales@techflowsolutions.com
- **Phone**: 1-800-TECHFLOW (1-800-832-4356)
- **Hours**: Monday-Friday, 9 AM - 6 PM EST
- **Address**: 123 Innovation Drive, Tech City, TC 12345
""",

    "pricing_plans.md": """# TechFlow Solutions - Pricing Plans

## Free Tier
- Up to 5 team members
- 3 active workflows
- 1GB storage
- Community support
- Basic analytics

## Professional ($29/user/month)
- Unlimited team members
- 50 active workflows
- 50GB storage
- Email support (24-hour response)
- Advanced analytics
- API access
- Custom integrations

## Enterprise ($99/user/month)
- Everything in Professional
- Unlimited workflows
- Unlimited storage
- Priority support (4-hour response)
- Dedicated account manager
- SSO and advanced security
- Custom SLA
- On-premise deployment option

## Billing
- Monthly or annual billing (20% discount for annual)
- Credit card, ACH, or wire transfer
- 30-day money-back guarantee
""",

    "getting_started.md": """# Getting Started with TechFlow

## Quick Start Guide

### 1. Create Your Account
Visit https://app.techflowsolutions.com/signup and create your account using your work email.

### 2. Set Up Your Workspace
- Choose a workspace name (usually your company name)
- Invite team members via email
- Configure basic settings

### 3. Create Your First Workflow
1. Click "New Workflow" in the dashboard
2. Choose a template or start from scratch
3. Add triggers (e.g., "When email received")
4. Add actions (e.g., "Create task")
5. Test and activate

### 4. Connect Integrations
Popular integrations include:
- Slack
- Microsoft Teams
- Google Workspace
- Salesforce
- HubSpot
- Zapier

### 5. Join Our Community
- Community Forum: https://community.techflowsolutions.com
- Weekly Webinars: Every Wednesday at 2 PM EST
- Documentation: https://docs.techflowsolutions.com
""",

    "troubleshooting.md": """# Troubleshooting Common Issues

## Login Problems

### "Invalid credentials" error
1. Verify you're using the correct email address
2. Check Caps Lock is off
3. Try password reset if needed
4. Clear browser cache and cookies

### Two-factor authentication issues
1. Ensure your authenticator app time is synced
2. Use backup codes if available
3. Contact support to reset 2FA

## Workflow Issues

### Workflow not triggering
1. Check trigger conditions are met
2. Verify connected apps have valid authentication
3. Review workflow logs in the Activity tab
4. Ensure workflow is activated (not in draft mode)

### Actions failing
1. Check field mappings are correct
2. Verify required fields have values
3. Review error messages in execution logs
4. Test with sample data first

## Performance Issues

### Slow loading times
1. Clear browser cache
2. Try incognito/private mode
3. Check internet connection
4. Disable browser extensions temporarily

### Sync delays
- Normal sync time: 1-5 minutes
- Large data volumes may take longer
- Check status page: https://status.techflowsolutions.com

## Contact Support
If issues persist, contact support@techflowsolutions.com with:
- Your workspace name
- Workflow ID (if applicable)
- Screenshots of error messages
- Steps to reproduce
""",

    "security_policy.md": """# TechFlow Solutions Security Policy

## Data Protection

### Encryption
- All data encrypted in transit (TLS 1.3)
- Data at rest encrypted with AES-256
- Database connections use SSL

### Access Controls
- Role-based access control (RBAC)
- Two-factor authentication (2FA) available
- Single Sign-On (SSO) for Enterprise plans
- IP allowlisting option

### Compliance
- SOC 2 Type II certified
- GDPR compliant
- HIPAA compliant (Business Associate Agreements available)
- Regular third-party security audits

## Data Handling

### Data Retention
- Active accounts: Data retained indefinitely
- Deleted items: 30-day recovery window
- Cancelled accounts: 90-day retention, then permanent deletion
- Backup retention: 1 year

### Data Location
- Primary: US-East (Virginia)
- EU customers: EU-West (Ireland) available
- Enterprise: Custom region selection

## Incident Response

### Reporting Security Issues
Email: security@techflowsolutions.com
Response time: Within 24 hours

### Security Updates
- Critical patches: Within 24 hours
- Regular updates: Monthly maintenance windows
- Status page: https://status.techflowsolutions.com

## User Responsibilities
- Use strong, unique passwords
- Enable 2FA where possible
- Report suspicious activity immediately
- Follow company data handling policies
""",

    "api_documentation.md": """# TechFlow API Documentation

## Overview
The TechFlow API allows you to programmatically manage workflows, tasks, and integrations.

## Authentication
All API requests require an API key in the Authorization header:
```
Authorization: Bearer YOUR_API_KEY
```

## Base URL
```
https://api.techflowsolutions.com/v1
```

## Rate Limits
- Free: 100 requests/hour
- Professional: 1,000 requests/hour
- Enterprise: 10,000 requests/hour

## Endpoints

### Workflows
- `GET /workflows` - List all workflows
- `POST /workflows` - Create new workflow
- `GET /workflows/{id}` - Get workflow details
- `PUT /workflows/{id}` - Update workflow
- `DELETE /workflows/{id}` - Delete workflow
- `POST /workflows/{id}/execute` - Execute workflow manually

### Tasks
- `GET /tasks` - List tasks
- `POST /tasks` - Create task
- `GET /tasks/{id}` - Get task details
- `PUT /tasks/{id}` - Update task
- `DELETE /tasks/{id}` - Delete task

### Webhooks
- `POST /webhooks` - Register webhook
- `GET /webhooks` - List webhooks
- `DELETE /webhooks/{id}` - Remove webhook

## Error Codes
- `200` - Success
- `400` - Bad Request
- `401` - Unauthorized
- `403` - Forbidden
- `404` - Not Found
- `429` - Rate Limited
- `500` - Server Error

## SDKs
- Python: `pip install techflow-api`
- JavaScript: `npm install @techflow/api`
- Ruby: `gem install techflow-api`
""",

    "faq.md": """# Frequently Asked Questions

## Account & Billing

**Q: How do I upgrade my plan?**
A: Go to Settings > Billing > Change Plan. Changes take effect immediately.

**Q: Can I get a refund?**
A: We offer a 30-day money-back guarantee for new subscriptions.

**Q: How do I cancel my account?**
A: Go to Settings > Billing > Cancel Subscription. Data is retained for 90 days.

**Q: Do you offer discounts for nonprofits?**
A: Yes! Contact sales@techflowsolutions.com for nonprofit pricing.

## Features & Usage

**Q: What's the difference between workflows and tasks?**
A: Workflows are automated processes with triggers and actions. Tasks are individual work items created by workflows or users.

**Q: Can I import data from other tools?**
A: Yes! We support imports from Asana, Trello, Monday.com, and CSV files.

**Q: Is there a mobile app?**
A: Yes, available for iOS and Android. Search "TechFlow" in your app store.

**Q: Can I white-label the platform?**
A: White-labeling is available on Enterprise plans.

## Technical

**Q: What browsers are supported?**
A: Chrome, Firefox, Safari, and Edge (latest 2 versions).

**Q: Do you have an on-premise option?**
A: Yes, available for Enterprise customers.

**Q: What uptime guarantee do you offer?**
A: 99.9% uptime SLA for Professional and Enterprise plans.

**Q: How do I report a bug?**
A: Email support@techflowsolutions.com or use the in-app feedback button.
"""
}


def generate_sample_data(output_dir: Path = SAMPLE_DATA_DIR) -> int:
    """
    Generate sample company documentation files.
    
    Returns number of files created.
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    created_count = 0
    
    for filename, content in SAMPLE_DOCUMENTS.items():
        file_path = output_dir / filename
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            print(f"Created: {file_path}")
            created_count += 1
        except Exception as e:
            print(f"Error creating {file_path}: {e}")
    
    return created_count


if __name__ == "__main__":
    count = generate_sample_data()
    print(f"\nGenerated {count} sample documents in {SAMPLE_DATA_DIR}")

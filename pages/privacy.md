title: Privacy Policy - Subscriber Role
description: Privacy policy for Subscriber Role Discord bot. Learn how we handle your data.

# Privacy Policy for Subscriber Role

[Return to Home](/)

Last updated: {{date}}

## Overview

**Subscriber Role** operates as a Discord bot and web service that provides subscription verification functionality. This page informs users about our policies regarding the collection, use, and disclosure of personal information. If you use our service, you agree to the collection and use of information as described in this policy. We will not use or share your information with anyone except as described herein.

## YouTube API and Google Terms of Service

This application makes use of YouTube API services to verify your subscription status. Please review these Google and YouTube's terms and policies:

[Google Privacy Policy](https://policies.google.com/privacy)
[YouTube Terms of Service](https://www.youtube.com/t/terms)

By using our application and connecting your Google/YouTube account, you agree to be bound by YouTube's Terms of Service and Google's Privacy Policy.

## 1. Information We Collect

When you use the `/verify` command and authenticate securely through Google OAuth2, we collect the following:

### 1.1 Discord Data

- **Discord ID:** Your unique identifier on Discord, allowing us to assign roles appropriately.
- **Guild and Server Configuration:** Server ID and channel configuration data associated with the Discord server.

### 1.2 Google and YouTube Data

Through the YouTube API, we access the following specific Google user data:

- **YouTube Subscription Status:** We ask YouTube whether you are subscribed to the channel chosen by the server administrator. We do not retrieve or store your list of subscriptions.
- **YouTube Subscription Date:** We read the date you subscribed to that channel to assign tier roles. It is not stored.
- **YouTube Account Identifier:** We store a one-way hash of your YouTube channel ID so that one YouTube account cannot be linked to multiple members of the same server.
- **OAuth2 Refresh Token:** We securely store an offline access token to periodically re-check your subscription status without requiring re-authentication.

**Important:** We only access to view your subscription data. We do **NOT** access your email address, password, personal contact information, watch history, private videos or playlists, YouTube comments, interactions, or any other Google services or data not explicitly listed above.

## 2. How We Use Your Information

We use your information exclusively to provide the core functionality of the bot:

- To verify your subscription to the required YouTube channel.
- To assign or remove the designated "Subscriber" role automatically in Discord.
- To maintain your verification status across multiple checks.

We do not sell, rent, lease, or share your data with any third parties. We will not use your information for marketing, advertising, or any purpose other than providing the Subscriber Role service.

## 3. Log Data

When you visit or use our service, we automatically collect certain information ("Log Data"). This may include:

- Your computer's Internet Protocol (IP) address
- Browser version and type
- Pages visited and time spent on each page
- Date and time of your requests
- Other statistics and diagnostic information

This information is used to maintain and improve the service, monitor for security threats, and analyze service usage patterns.

## 4. Cookies

Our website may use cookies, which are small data files stored on your computer's hard drive. Cookies help us:

- Remember your preferences and settings
- Improve user experience
- Protect against unauthorized access
- Track website performance and analytics

You can choose to accept or refuse cookies through your browser settings. However, refusing cookies may limit your ability to use certain features of our service.

## 5. Security and Data Protection

We value your trust and are committed to protecting your information. We employ industry-standard encryption and security measures:

- OAuth2 tokens are encrypted both in transit and at rest in our database
- All data transmissions use HTTPS/TLS encryption
- Access to your data is restricted and access-controlled
- We implement security procedures to protect confidentiality

However, no method of electronic transmission or storage is 100% secure. While we implement reasonable security measures, we cannot guarantee absolute security of your information.

## 6. Data Retention and Deletion

Your authentication tokens are stored securely in our database only as long as necessary to provide the service. If you wish to revoke our access at any time, you can do so from your [Google Account Permissions page](https://security.google.com/settings/security/permissions). Revoking access will result in:

- Automatic removal of your "Subscriber" role on Discord during the next verification check
- Deletion of your stored refresh token from our database
- Stored tokens that could not be re-checked for {{retention_days}} days are deleted as well
- Cessation of all subscription verification checks for your account

**Data Requests:** You have the right to request access to, edit, or delete your personal data. All such requests will be processed within 7 days of receipt. To submit a data request, deletion request, or to receive your data package, please contact us at [team@subscriber.gg](mailto:team@subscriber.gg) with your Discord ID and details of your request.

## 7. Service Providers

We may employ third-party companies and individuals to facilitate our service, including:

- Google/YouTube API services for subscription verification
- Discord API services for role management
- Hosting and database companies

These third parties have access to your information only to the extent necessary to perform the functions assigned to them and are obligated not to disclose or use the information for any other purpose.

## 8. Children's Privacy

Our service does not address anyone under the age of 13. We do not knowingly collect personal identifiable information from children under 13. If we discover that a child under 13 has provided us with personal information, we will immediately delete this information from our servers. If you are a parent or guardian and believe your child has provided us with information, please contact us immediately.

## 9. Links to Other Sites

Our service may contain links to third-party websites. These external sites are not operated by us, and we are not responsible for their privacy practices, content, or policies. We strongly advise you to review the privacy policies of any third-party sites before providing your information.

## 10. Changes to This Privacy Policy

We may update this Privacy Policy from time to time as our service evolves or in response to changes in law. We will notify you of significant changes by posting the updated policy on this page with an updated "Last updated" date. Continued use of the service after changes constitutes your acceptance of the updated policy.

## 11. Contact Us

If you have any questions, concerns, or suggestions about this Privacy Policy, or if you wish to make a data request, deletion request, or receive your data package, please contact the developer via email at [team@subscriber.gg](mailto:team@subscriber.gg).

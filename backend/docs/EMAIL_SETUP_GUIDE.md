# 📧 Email Setup Guide for DataTrack

## Quick Setup for Testing with Gmail

### 1. Get Your Resend API Key
1. Go to [resend.com](https://resend.com) and create an account
2. Go to **API Keys** section
3. Click **Create API Key**
4. Copy the key (starts with `re_`)

### 2. Configure Environment
Update your `.env` file:
```env
# Email Configuration
RESEND_API_KEY=re_your_actual_api_key_here
FROM_EMAIL=noreply@yourdomain.com
ADMIN_EMAIL=kasimlohar2@gmail.com
TEST_EMAIL=kasimlohar2@gmail.com
```

### 3. Domain Setup (For Production)

#### Option A: Use Your Purchased Domain
1. In Resend dashboard, go to **Domains**
2. Click **Add Domain**
3. Enter your domain from name.com
4. Add the DNS records to your name.com account:
   - **SPF Record** (TXT): `v=spf1 include:_spf.resend.com ~all`
   - **DKIM Record** (CNAME): Copy from Resend dashboard
   - **DMARC Record** (TXT): `v=DMARC1; p=none;`
5. Wait 5-10 minutes for propagation
6. Click **Verify** in Resend

#### Option B: Use Resend's Free Domain (Instant)
For testing, you can use Resend's shared domain:
```env
FROM_EMAIL=onboarding@resend.dev
```

### 4. Test Email Setup

Run the test script:
```bash
cd backend
python test_email_setup.py
```

This will:
- ✅ Test API connection
- ✅ Send test email to your Gmail
- ✅ Verify DataTrack integration

### 5. DNS Records for Name.com

When you're ready to use your domain, add these records in your name.com DNS:

```
Type: TXT
Name: @
Value: v=spf1 include:_spf.resend.com ~all

Type: CNAME
Name: [provided by Resend]
Value: [provided by Resend]

Type: TXT
Name: _dmarc
Value: v=DMARC1; p=none; rua=mailto:kasimlohar2@gmail.com
```

### 6. Testing Checklist

- [ ] Resend account created
- [ ] API key copied to `.env` file
- [ ] Test script runs successfully
- [ ] Email received in Gmail inbox
- [ ] Backend notification service working
- [ ] Ready for demo! 🚀

### 7. Troubleshooting

**Email not received?**
- Check Gmail spam folder
- Verify API key is correct
- Try using `onboarding@resend.dev` for testing

**403 Forbidden error?**
- Domain not verified yet
- Use Resend's free domain for testing
- Check DNS propagation

**Need help?**
- Run `python test_email_setup.py` for diagnostics
- Check backend logs for detailed errors

---

**Ready for SIH Demo**: Once emails are working, your DataTrack system will automatically send notifications for critical safety documents! 🎯

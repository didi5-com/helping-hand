# Payment System Testing Guide

This guide provides step-by-step instructions to test the payment integrations for the Helping Hands Together charity platform.

## Table of Contents
1. [Environment Setup](#environment-setup)
2. [PayPal Testing](#paypal-testing)
3. [Crypto (Coinbase Commerce) Testing](#crypto-testing)
4. [Manual Payment Fallback Testing](#manual-fallback-testing)
5. [Error Logging Verification](#error-logging)
6. [Environment-Specific Testing](#environment-testing)

---

## Environment Setup

### Step 1: Configure Environment Variables

Create a `.env` file in your project root (copy from `.env.example`):

```bash
cp .env.example .env
```

### Step 2: Configure Payment Credentials

#### For PayPal Sandbox Testing:
1. Go to https://developer.paypal.com/dashboard/
2. Create a sandbox account or log in
3. Navigate to "Apps & Credentials"
4. Create a new app or use existing app
5. Copy the **Client ID** and **Secret** from the sandbox section
6. Add to `.env`:
   ```
   PAYPAL_CLIENT_ID=your-sandbox-client-id
   PAYPAL_SECRET=your-sandbox-secret
   PAYPAL_MODE=sandbox
   PAYPAL_RECEIVE_EMAIL=your-paypal-email@example.com
   ```

#### For Coinbase Commerce Testing:
1. Go to https://commerce.coinbase.com/
2. Sign up or log in
3. Navigate to Settings → API Keys
4. Create a new API key
5. Add to `.env`:
   ```
   COINBASE_API_KEY=your-coinbase-api-key
   COINBASE_WEBHOOK_SECRET=your-webhook-secret
   CRYPTO_WALLET_ADDRESS=your-btc-wallet-address
   CRYPTO_CURRENCY=BTC
   ```

---

## PayPal Testing

### Test Case 1: Successful PayPal Payment (Sandbox)

**Prerequisites:**
- PayPal sandbox credentials configured
- `PAYPAL_MODE=sandbox` in `.env`

**Steps:**
1. Start your Flask application:
   ```bash
   python main.py
   ```

2. Navigate to a campaign page

3. Fill in the donation form:
   - Name: Test Donor
   - Email: test@example.com
   - Amount: 25.00
   - Payment Method: PayPal

4. Click "Donate Now"

5. **Expected Result:**
   - Redirected to PayPal sandbox login page
   - Can log in with sandbox buyer account
   - Complete payment
   - Redirected back to success page
   - Donation status: "completed"
   - Campaign raised amount updated

6. **Check Logs:**
   ```bash
   cat instance/logs/payment_activities.log
   ```
   Should show: "PayPal order created successfully"

### Test Case 2: PayPal API Failure (Fallback)

**Steps:**
1. Set invalid PayPal credentials in `.env`:
   ```
   PAYPAL_CLIENT_ID=invalid-key
   ```

2. Restart the application

3. Try to make a donation with PayPal

4. **Expected Result:**
   - Flash message: "Payment API unavailable"
   - Redirected to manual payment instructions page
   - Shows PayPal email from `PAYPAL_RECEIVE_EMAIL`
   - Donation status remains "pending"

5. **Check Logs:**
   ```bash
   cat instance/logs/payment_errors.log
   ```
   Should show: "Failed to get PayPal access token"

---

## Crypto Testing

### Test Case 3: Successful Coinbase Commerce Payment

**Prerequisites:**
- Coinbase Commerce API key configured

**Steps:**
1. Fill in donation form with Crypto payment method

2. Click "Donate Now"

3. **Expected Result:**
   - Redirected to Coinbase Commerce hosted payment page
   - Shows QR code and wallet addresses
   - Can select cryptocurrency (BTC, ETH, etc.)
   - Payment confirmation handled by webhook

4. **Check Logs:**
   ```bash
   cat instance/logs/payment_activities.log
   ```
   Should show: "Coinbase charge created successfully"

### Test Case 4: Coinbase API Failure (Fallback)

**Steps:**
1. Remove or set invalid `COINBASE_API_KEY` in `.env`:
   ```
   COINBASE_API_KEY=
   ```

2. Restart application

3. Try crypto donation

4. **Expected Result:**
   - Flash message about API unavailability
   - Redirected to manual payment page
   - Shows wallet address from `CRYPTO_WALLET_ADDRESS`
   - Shows currency from `CRYPTO_CURRENCY`
   - Copy button works for wallet address

5. **Check Logs:**
   ```bash
   cat instance/logs/payment_activities.log
   ```
   Should show: "Coinbase API key not configured, using fallback"

---

## Manual Fallback Testing

### Test Case 5: Network Failure Simulation

**Steps:**
1. Configure valid API keys

2. Temporarily disable internet (or use firewall to block API endpoints)

3. Try making a donation

4. **Expected Result:**
   - Automatic fallback to manual payment instructions
   - Shows appropriate payment details (email or wallet)
   - User-friendly error message
   - Donation recorded as "pending"

5. **Verify Logging:**
   ```bash
   tail -n 50 instance/logs/payment_errors.log
   ```
   Should show connection errors and fallback activation

---

## Error Logging

### Verify Log Files Created

**Check log directory:**
```bash
ls -la instance/logs/
```

**Expected files:**
- `payment_errors.log` - Contains all ERROR level logs
- `payment_activities.log` - Contains all INFO and ERROR logs

### Log Format Verification

**View error log:**
```bash
cat instance/logs/payment_errors.log
```

**Expected format:**
```
2025-10-12 10:30:45 - payment_logger - ERROR - PayPal access token request failed: Connection timeout
2025-10-12 10:31:20 - payment_logger - ERROR - Coinbase charge creation failed. Status: 401
```

---

## Environment Testing

### Test Case 6: Replit vs Render Detection

**On Replit:**
```bash
# Check environment
python -c "import os; print('REPL_ID' in os.environ)"
```

**Expected:** Should print `True` on Replit

**On Render:**
```bash
# Check environment
python -c "import os; print('RENDER' in os.environ)"
```

**Expected:** Should print `True` on Render

### Test Case 7: Environment-Based API Mode

**Configuration:**
- On **Replit**: Use sandbox mode, manual fallback readily available
- On **Render**: Use live mode for production

**Verify in code:**
```python
from payments import IS_RENDER, IS_REPLIT
print(f"Running on Render: {IS_RENDER}")
print(f"Running on Replit: {IS_REPLIT}")
```

---

## Complete Test Checklist

- [ ] PayPal sandbox payment succeeds
- [ ] PayPal API failure triggers fallback
- [ ] Coinbase Commerce payment succeeds  
- [ ] Coinbase API failure triggers fallback
- [ ] Manual payment instructions display correctly
- [ ] Log files are created in `instance/logs/`
- [ ] Error logs capture all payment failures
- [ ] Activity logs capture successful payments
- [ ] Environment variables load correctly
- [ ] Fallback email/wallet addresses display when needed
- [ ] Donation status updates correctly
- [ ] Campaign raised amount updates on success
- [ ] User receives appropriate flash messages
- [ ] Manual payment template is accessible
- [ ] Copy wallet address button works
- [ ] Payment instructions are clear and complete

---

## Troubleshooting

### Issue: "No module named 'requests'"
**Solution:**
```bash
pip install -r requirements.txt
```

### Issue: PayPal returns 401 Unauthorized
**Solution:**
- Verify `PAYPAL_CLIENT_ID` and `PAYPAL_SECRET` are correct
- Ensure `PAYPAL_MODE` matches your credentials (sandbox/live)
- Check credentials are from the same sandbox/live environment

### Issue: Logs not being created
**Solution:**
```bash
mkdir -p instance/logs
python main.py
```

### Issue: Fallback email/wallet not showing
**Solution:**
- Verify `PAYPAL_RECEIVE_EMAIL` is set in `.env`
- Verify `CRYPTO_WALLET_ADDRESS` is set in `.env`
- Restart application after changing `.env`

---

## Additional Resources

- **PayPal Sandbox Testing:** https://developer.paypal.com/tools/sandbox/
- **PayPal API Reference:** https://developer.paypal.com/docs/api/overview/
- **Coinbase Commerce Docs:** https://commerce.coinbase.com/docs/
- **Flask Environment Variables:** https://flask.palletsprojects.com/en/2.3.x/config/

---

## Support

If you encounter issues during testing:
1. Check the error logs: `instance/logs/payment_errors.log`
2. Verify all environment variables are set correctly
3. Ensure API credentials are valid and active
4. Test with manual fallback to isolate API issues

For production deployment, always:
- Use `PAYPAL_MODE=live` with live credentials
- Test all payment flows in staging first
- Monitor logs regularly for errors
- Keep fallback payment info updated

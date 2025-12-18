# 🔒 Security Policy

## Reporting Security Issues

If you discover a security vulnerability in SmartGradeX, please report it by:

1. **DO NOT** create a public GitHub issue
2. Email the repository owner directly through GitHub
3. Provide detailed information about the vulnerability

We take security seriously and will respond as quickly as possible.

---

## Security Best Practices

### For Users

1. **Environment Variables**
   - Never commit `.env` files to Git
   - Keep your `.env` file secure
   - Use strong, unique passwords

2. **Email Configuration**
   - Use Gmail App Passwords (not your actual password)
   - Enable 2-Factor Authentication
   - Regularly rotate app passwords

3. **Django SECRET_KEY**
   - Generate a new secret key for production
   - Never share your secret key
   - Keep it in `.env` file only

4. **Database**
   - Never commit `db.sqlite3` to Git
   - Use proper database backups
   - In production, use PostgreSQL or MySQL

5. **File Uploads**
   - Never commit media files to Git
   - Validate all uploaded files
   - Use virus scanning in production

### For Developers

1. **Before Committing**
   ```bash
   # Check what files will be committed
   git status
   
   # Make sure .env is NOT listed
   # Make sure db.sqlite3 is NOT listed
   # Make sure media/ files are NOT listed
   ```

2. **Generate New SECRET_KEY**
   ```python
   from django.core.management.utils import get_random_secret_key
   print(get_random_secret_key())
   ```

3. **Production Settings**
   - Set `DEBUG = False`
   - Configure proper `ALLOWED_HOSTS`
   - Use HTTPS only
   - Enable CSRF protection
   - Configure security headers

---

## Known Security Considerations

### 1. OCR Processing
- Uploaded PDFs are processed on the server
- Consider file size limits in production
- Implement rate limiting for uploads

### 2. Email Notifications
- Gmail rate limits apply
- Use dedicated email service in production
- Consider using services like SendGrid or AWS SES

### 3. User Authentication
- Passwords are hashed using Django's default (PBKDF2)
- Session security is enabled
- CSRF protection is active

---

## Dependencies

We regularly update dependencies to patch security vulnerabilities:

```bash
# Check for outdated packages
pip list --outdated

# Update all packages
pip install -U -r requirements.txt
```

Key security-sensitive dependencies:
- Django (web framework)
- Pillow (image processing)
- pytesseract (OCR)
- sentence-transformers (SBERT)

---

## Compliance

- **GDPR**: Be mindful of student data privacy
- **FERPA**: Applicable for US educational institutions
- **Data Retention**: Configure appropriate retention policies

---

## Security Checklist for Deployment

- [ ] `.env` file is NOT in Git
- [ ] New SECRET_KEY generated
- [ ] DEBUG = False
- [ ] ALLOWED_HOSTS configured
- [ ] HTTPS enabled
- [ ] Database secured
- [ ] File uploads validated
- [ ] Rate limiting enabled
- [ ] Security headers configured
- [ ] Regular backups scheduled
- [ ] Monitoring and logging active

---

*Last Updated: December 2025*
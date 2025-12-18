import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'smartgradex_project.settings')
django.setup()

from django.contrib.auth.models import User

print("\n" + "="*60)
print("USER EMAIL VERIFICATION")
print("="*60)

users = User.objects.all()

if users.count() == 0:
    print("⚠️ No users found in database")
else:
    for user in users:
        email_status = user.email if user.email else "❌ NO EMAIL SET"
        print(f"Username: {user.username}")
        print(f"Email: {email_status}")
        print(f"Full Name: {user.get_full_name() or 'Not set'}")
        print("-" * 60)

print("\n⚠️ IMPORTANT: If any user has NO EMAIL SET, emails will not be sent!")
print("To fix: Go to Django admin and add email addresses to user accounts")
print("="*60 + "\n")

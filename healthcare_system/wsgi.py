import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'healthcare_system.settings')

application = get_wsgi_application()

# Run migrations on serverless startup
if os.getenv('VERCEL') == '1':
    from django.core.management import call_command
    try:
        call_command('migrate', interactive=False)
    except Exception as e:
        print(f"Migrations failed on startup: {e}")

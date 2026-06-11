import json
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from accounts.models import Patient, Doctor
from medical.models import Disease, Medicine

User = get_user_model()

class Command(BaseCommand):
    help = 'Seeds the database with test users, sample diseases, and medicines.'

    def handle(self, *args, **kwargs):
        self.stdout.write('Seeding database with default datasets...')
        
        # 1. Create Default Users
        # Admin
        admin_user, created = User.objects.get_or_create(
            username='admin',
            email='admin@healthai.com',
            defaults={'role': 'admin', 'is_staff': True, 'is_superuser': True}
        )
        if created:
            admin_user.set_password('AdminPassword123')
            admin_user.save()
            self.stdout.write(self.style.SUCCESS('Created Admin login: username=admin, password=AdminPassword123'))
        else:
            self.stdout.write('Admin user already exists.')

        # Doctor
        doc_user, created = User.objects.get_or_create(
            username='doctor',
            email='doctor@healthai.com',
            defaults={'role': 'doctor'}
        )
        if created:
            doc_user.set_password('DoctorPassword123')
            doc_user.save()
            # Create Doctor Profile
            Doctor.objects.create(
                user=doc_user,
                name='Jane Smith',
                email='doctor@healthai.com',
                specialization='Cardiology',
                qualification='MD, FACC',
                experience=12,
                hospital='City General Hospital',
                consultation_fee=120.00,
                available_days='Monday, Tuesday, Wednesday, Thursday, Friday',
                available_time_start='09:00:00',
                available_time_end='17:00:00'
            )
            self.stdout.write(self.style.SUCCESS('Created Doctor login: username=doctor, password=DoctorPassword123'))
        else:
            self.stdout.write('Doctor user already exists.')

        # Patient
        pat_user, created = User.objects.get_or_create(
            username='patient',
            email='patient@healthai.com',
            defaults={'role': 'patient'}
        )
        if created:
            pat_user.set_password('PatientPassword123')
            pat_user.save()
            # Create Patient Profile
            Patient.objects.create(
                user=pat_user,
                full_name='John Doe',
                email='patient@healthai.com',
                phone='+1-555-0199',
                age=34,
                gender='M',
                blood_group='O+',
                address='456 Health Boulevard, New York, NY',
                emergency_contact_name='Mary Doe',
                emergency_contact_phone='+1-555-0188',
                health_risk_score=15
            )
            self.stdout.write(self.style.SUCCESS('Created Patient login: username=patient, password=PatientPassword123'))
        else:
            self.stdout.write('Patient user already exists.')

        # 2. Seed Diseases
        diseases_to_seed = [
            {
                "disease_name": "Influenza (Flu)",
                "description": "A highly contagious viral infection that attacks the respiratory system.",
                "symptoms": json.dumps(["fever", "cough", "headache", "fatigue", "body_pain", "sore_throat"]),
                "precautions": json.dumps(["Drink fluids", "Get plenty of rest", "Avoid close contact with others"]),
                "treatment": "Rest, hydration, and antiviral medications in severe cases."
            },
            {
                "disease_name": "Common Cold",
                "description": "A mild viral infection of the nose and throat.",
                "symptoms": json.dumps(["cough", "sore_throat", "fatigue", "headache"]),
                "precautions": json.dumps(["Stay warm", "Wash hands regularly", "Drink warm liquids"]),
                "treatment": "Symptomatic relief via decongestants, fluids, and rest."
            },
            {
                "disease_name": "COVID-19",
                "description": "A respiratory illness caused by the SARS-CoV-2 virus.",
                "symptoms": json.dumps(["fever", "cough", "fatigue", "breathing_difficulty", "body_pain", "sore_throat"]),
                "precautions": json.dumps(["Wear a mask", "Isolate immediately", "Monitor blood oxygen levels"]),
                "treatment": "Symptomatic treatment, antivirals (e.g. Paxlovid), and isolation."
            },
            {
                "disease_name": "Food Poisoning",
                "description": "An illness caused by consuming contaminated food or water.",
                "symptoms": json.dumps(["vomiting", "stomach_pain", "fatigue"]),
                "precautions": json.dumps(["Drink oral rehydration solutions", "Avoid solid food initially", "Wash hands before eating"]),
                "treatment": "Hydration, electrolyte replacement, and antibiotics if bacterial."
            },
            {
                "disease_name": "Migraine",
                "description": "A neurological condition causing intense, throbbing headaches.",
                "symptoms": json.dumps(["headache", "vomiting", "fatigue"]),
                "precautions": json.dumps(["Rest in dark, quiet room", "Identify dietary triggers", "Maintain sleep schedule"]),
                "treatment": "Painkillers, triptans, and preventative medication."
            },
            {
                "disease_name": "GERD (Acid Reflux)",
                "description": "A chronic digestive disease where stomach acid flows back into the food pipe.",
                "symptoms": json.dumps(["chest_pain", "stomach_pain"]),
                "precautions": json.dumps(["Avoid spicy foods", "Do not lie down right after eating", "Eat smaller meals"]),
                "treatment": "Antacids, H2 blockers, and proton pump inhibitors."
            },
            {
                "disease_name": "Bronchitis",
                "description": "Inflammation of the lining of the bronchial tubes.",
                "symptoms": json.dumps(["cough", "breathing_difficulty", "fatigue"]),
                "precautions": json.dumps(["Use a humidifier", "Avoid tobacco smoke", "Drink warm water"]),
                "treatment": "Rest, cough suppressants, and bronchodilators."
            },
            {
                "disease_name": "Pneumonia",
                "description": "An infection that inflames the air sacs in one or both lungs.",
                "symptoms": json.dumps(["fever", "cough", "breathing_difficulty", "chest_pain", "fatigue"]),
                "precautions": json.dumps(["Seek medical care immediately", "Rest completely", "Use oxygen therapy if prescribed"]),
                "treatment": "Antibiotics (if bacterial), antivirals, rest, and supportive therapy."
            },
            {
                "disease_name": "Gastroenteritis",
                "description": "Inflammation of the stomach and intestines, typically resulting from bacterial or viral infection.",
                "symptoms": json.dumps(["stomach_pain", "vomiting", "fatigue"]),
                "precautions": json.dumps(["Drink fluids in small sips", "Follow a bland diet (BRAT)", "Avoid dairy and caffeine"]),
                "treatment": "Fluid replacement, rest, and antimicrobials if necessary."
            },
            {
                "disease_name": "Heart Attack",
                "description": "A critical medical emergency where blood flow to the heart muscle is abruptly cut off.",
                "symptoms": json.dumps(["chest_pain", "breathing_difficulty", "fatigue"]),
                "precautions": json.dumps(["Call emergency medical services immediately", "Take aspirin if advised", "Sit down and stay calm"]),
                "treatment": "Emergency angioplasty, thrombolytics, and immediate critical care."
            }
        ]

        for d in diseases_to_seed:
            Disease.objects.get_or_create(
                disease_name=d["disease_name"],
                defaults={
                    "description": d["description"],
                    "symptoms": d["symptoms"],
                    "precautions": d["precautions"],
                    "treatment": d["treatment"]
                }
            )
        self.stdout.write(self.style.SUCCESS(f'Successfully seeded {len(diseases_to_seed)} diseases.'))

        # 3. Seed Medicines
        medicines_to_seed = [
            {
                "medicine_name": "Paracetamol",
                "manufacturer": "GlaxoSmithKline",
                "dosage": "500mg",
                "usage": "Used to treat mild-to-moderate pain (colds, headaches, toothaches) and reduce fever.",
                "side_effects": "Rare. Allergic reactions or skin rashes. Excessive dose causes liver damage.",
                "precautions": "Do not exceed 4g (8 tablets) in 24 hours. Avoid alcohol."
            },
            {
                "medicine_name": "Ibuprofen",
                "manufacturer": "Pfizer",
                "dosage": "400mg",
                "usage": "Nonsteroidal anti-inflammatory drug (NSAID) used to relieve pain, swelling, and fever.",
                "side_effects": "Nausea, heartburn, stomach irritation, or dizziness.",
                "precautions": "Take with food. Inform doctor if you have kidney issues or stomach ulcers."
            },
            {
                "medicine_name": "Amoxicillin",
                "manufacturer": "Novartis",
                "dosage": "500mg",
                "usage": "Broad-spectrum penicillin antibiotic used to treat bacterial infections (pneumonia, bronchitis).",
                "side_effects": "Diarrhea, nausea, vomiting, or skin rash.",
                "precautions": "Complete the full prescribed course. Do not take if allergic to penicillin."
            },
            {
                "medicine_name": "Metformin",
                "manufacturer": "Merck",
                "dosage": "850mg",
                "usage": "Oral diabetes medicine that helps control blood sugar levels for Type 2 diabetes.",
                "side_effects": "Diarrhea, stomach pain, metallic taste, or gas.",
                "precautions": "Take with meals. Monitor blood sugar regularly."
            },
            {
                "medicine_name": "Atorvastatin",
                "manufacturer": "Viatris",
                "dosage": "20px",
                "usage": "Statin drug used to lower blood cholesterol levels and prevent cardiovascular events.",
                "side_effects": "Muscle aches, headache, joint pain, or mild diarrhea.",
                "precautions": "Avoid grapefruit juice. Inform doctor if experiencing unexplained muscle weakness."
            }
        ]

        for m in medicines_to_seed:
            Medicine.objects.get_or_create(
                medicine_name=m["medicine_name"],
                defaults={
                    "manufacturer": m["manufacturer"],
                    "dosage": m["dosage"],
                    "usage": m["usage"],
                    "side_effects": m["side_effects"],
                    "precautions": m["precautions"]
                }
            )
        self.stdout.write(self.style.SUCCESS(f'Successfully seeded {len(medicines_to_seed)} medicines.'))
        self.stdout.write(self.style.SUCCESS('Database seeding complete!'))

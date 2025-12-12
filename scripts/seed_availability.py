import boto3
import sys

# Usage: python seed_availability.py <CREW_TABLE> <EQUIPMENT_TABLE>

if len(sys.argv) < 3:
    print("Usage: python seed_availability.py <CREW_TABLE_NAME> <EQUIPMENT_TABLE_NAME>")
    sys.exit(1)

crew_table_name = sys.argv[1]
eq_table_name = sys.argv[2]

dynamodb = boto3.resource('dynamodb', region_name='us-east-1')

# 1. Seed Crew
print(f"👷 Seeding Crew into {crew_table_name}...")
crew_table = dynamodb.Table(crew_table_name)
crews = [
    {'crew_id': 'CREW_ALPHA', 'name': 'Alpha Team (Concrete)', 'status': 'AVAILABLE'},
    {'crew_id': 'CREW_BETA',  'name': 'Beta Team (Framing)',  'status': 'BUSY'},
    {'crew_id': 'CREW_GAMMA', 'name': 'Gamma Team (Electric)', 'status': 'AVAILABLE'}
]
with crew_table.batch_writer() as batch:
    for item in crews:
        batch.put_item(Item=item)

# 2. Seed Equipment
print(f"🚜 Seeding Equipment into {eq_table_name}...")
eq_table = dynamodb.Table(eq_table_name)
equipment = [
    {'equipment_id': 'EXCAVATOR_01', 'name': 'CAT 320 Excavator', 'status': 'AVAILABLE'},
    {'equipment_id': 'CRANE_05',     'name': 'Tower Crane',       'status': 'MAINTENANCE'},
    {'equipment_id': 'MIXER_02',     'name': 'Concrete Mixer',    'status': 'AVAILABLE'}
]
with eq_table.batch_writer() as batch:
    for item in equipment:
        batch.put_item(Item=item)

print("✅ All availability data seeded.")
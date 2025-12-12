import boto3
import sys
from decimal import Decimal

if len(sys.argv) < 2:
    print("Usage: python seed_data.py <materials_pricing_y>")
    sys.exit(1)

table_name = sys.argv[1]
dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
table = dynamodb.Table(table_name)

# DATA IN ENGLISH (Using Decimal for DynamoDB compliance)
items = [
    {'material_id': 'CEMENT', 'name': 'Cement Bag 50kg', 'price': Decimal('12.50')},
    {'material_id': 'BRICKS', 'name': 'Brick Pallet (100u)', 'price': Decimal('150.00')},
    {'material_id': 'WOOD',   'name': 'Lumber 2x4', 'price': Decimal('8.00')},
    {'material_id': 'SAND',   'name': 'Sand Cubic Meter', 'price': Decimal('45.00')}
]

print(f"🌱 Seeding data into {table_name}...")
try:
    with table.batch_writer() as batch:
        for item in items:
            batch.put_item(Item=item)
    print("✅ Data seeded successfully (English).")
except Exception as e:
    print(f"❌ Critical Error: {e}")
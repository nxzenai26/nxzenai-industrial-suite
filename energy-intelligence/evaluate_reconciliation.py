"""Independent arithmetic check for exported Energy Intelligence readings."""
import argparse,csv,json
from decimal import Decimal
def main():
 parser=argparse.ArgumentParser();parser.add_argument('export_csv');parser.add_argument('--expected-kwh',required=True);parser.add_argument('--expected-cost',required=True);args=parser.parse_args();rows=list(csv.DictReader(open(args.export_csv,newline='',encoding='utf-8')));actual_kwh=sum(Decimal(x['consumption_kwh']) for x in rows if x['consumption_kwh']);actual_cost=sum(Decimal(x['cost_estimate']) for x in rows if x['cost_estimate']);expected_kwh=Decimal(args.expected_kwh);expected_cost=Decimal(args.expected_cost);print(json.dumps({'actual_kwh':str(actual_kwh),'expected_kwh':str(expected_kwh),'kwh_variance':str(actual_kwh-expected_kwh),'actual_energy_charge':str(actual_cost),'expected_energy_charge':str(expected_cost),'cost_variance':str(actual_cost-expected_cost),'customer_bill_validation':'PENDING'},indent=2))
if __name__=='__main__':main()

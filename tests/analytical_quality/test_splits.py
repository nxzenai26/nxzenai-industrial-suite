from evaluate_splits import evaluate

def assert_gates(result):
 knowledge=result['knowledge'];assert knowledge['supported_correct']==knowledge['supported_total'];assert knowledge['unsupported_refused']==knowledge['unsupported_total']
 maintenance=result['predictive_maintenance'];assert maintenance['event_recall']==1;assert maintenance['false_incidents_per_asset_week']<=1;assert max(maintenance['latency_hours'],default=0)<=2
 vision=result['qualityvision'];assert vision['fn']==0 and vision['fp']==0

def test_development_split():assert_gates(evaluate('development'))
def test_calibration_split():assert_gates(evaluate('calibration'))

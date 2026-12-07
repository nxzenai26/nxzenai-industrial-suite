"""Read-only exact-match extraction benchmark for a customer JSONL manifest."""
import argparse,json,os,tempfile
from pathlib import Path
_state=tempfile.TemporaryDirectory(prefix='nxzenai-docflow-eval-');os.environ['APP_DB']=str(Path(_state.name)/'evaluation.db');os.environ['APP_CREDENTIAL_FILE']=str(Path(_state.name)/'credentials')
from app import extract
FIELDS=('kind','number','vendor','amount','po_ref')
def main():
 parser=argparse.ArgumentParser();parser.add_argument('manifest');args=parser.parse_args();manifest=Path(args.manifest).resolve();correct=total=0;results=[]
 for line in manifest.read_text(encoding='utf-8').splitlines():
  if not line.strip():continue
  case=json.loads(line);source=(manifest.parent/case['file']).resolve()
  if source.parent!=manifest.parent and manifest.parent not in source.parents:raise ValueError('Evaluation files must remain below the manifest directory')
  actual=extract(source.read_text(encoding='utf-8'),source.name);expected=case['expected'];matches={field:actual.get(field)==expected.get(field) for field in FIELDS if field in expected};correct+=sum(matches.values());total+=len(matches);results.append({'file':case['file'],'matches':matches})
 print(json.dumps({'documents':len(results),'critical_fields':total,'exact_matches':correct,'critical_field_exact_match':correct/total if total else None,'customer_validation':'PENDING until a sealed representative corpus is supplied','results':results},indent=2))
if __name__=='__main__':main()

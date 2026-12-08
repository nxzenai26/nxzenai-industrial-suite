import os,sys, tempfile, pathlib, hashlib
import fitz
import csv,io
import pytest
from concurrent.futures import ThreadPoolExecutor
from fastapi import HTTPException
from fastapi.testclient import TestClient
test_root=pathlib.Path(tempfile.mkdtemp())
os.environ['APP_DB']=str(test_root/'test.db')
os.environ['APP_CREDENTIAL_FILE']=str(test_root/'admin_credentials')
os.environ['NXZENAI_INTEGRATION_KEY']='isolated-test-integration-key'
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from app import app
client=TestClient(app)
password=(test_root/'admin_credentials').read_text().split('Password: ')[1].strip()
def login():
 r=client.post('/api/auth/login',json={'username':'admin','password':password})
 assert r.status_code==200,r.text
 return client

def upload(name):
 with open(pathlib.Path(__file__).resolve().parents[1]/'samples'/name,'rb') as f:
  r=client.post('/api/documents/upload',files={'file':(name,f,'text/plain')})
 return r

def test_three_way_matching_and_audit():
 assert client.get('/api/documents').status_code==401
 login()
 po=upload('purchase_order.txt');assert po.status_code==200,po.text
 assert client.post(f"/api/documents/{po.json()['id']}/review",json={'status':'approved','note':'Self approval should fail'}).status_code==403
 reviewer_password='StrongReviewerPassword2026!'
 assert client.post('/api/auth/users',json={'username':'reviewer1','password':reviewer_password,'role':'reviewer'}).status_code==200
 reviewer=TestClient(app)
 assert reviewer.post('/api/auth/login',json={'username':'reviewer1','password':reviewer_password}).status_code==200
 assert reviewer.post(f"/api/documents/{po.json()['id']}/review",json={'status':'approved','note':'Authorized purchase order'}).status_code==200
 receipt=upload('goods_receipt.txt');assert receipt.status_code==200,receipt.text
 rid=receipt.json()['id']
 assert client.post(f'/api/documents/{rid}/review',json={'status':'approved','note':'Receipt verified'}).status_code==403
 assert reviewer.post(f'/api/documents/{rid}/review',json={'status':'approved','note':'Receipt verified'}).status_code==200
 inv=upload('invoice_good.txt');assert inv.status_code==200,inv.text
 iid=inv.json()['id']
 match=client.get(f'/api/documents/{iid}/match').json();assert match['result']=='matched',match
 assert match['reviewed_quantities'] and match['discrepancies']==[]
 original=client.get(f'/api/documents/{iid}/original');assert original.status_code==200
 assert original.headers['x-content-sha256']==hashlib.sha256((pathlib.Path(__file__).resolve().parents[1]/'samples/invoice_good.txt').read_bytes()).hexdigest()
 assert client.post(f'/api/documents/{iid}/review',json={'status':'approved','note':'Self approval should fail'}).status_code==403
 assert reviewer.post(f'/api/documents/{iid}/review',json={'status':'approved','note':'Verified'}).status_code==200
 assert client.post(f'/api/documents/{iid}/review',json={'status':'rejected'}).status_code==409
 detail=client.get(f'/api/documents/{iid}/detail').json();assert len(detail['lines'])==2 and len(detail['history'])==1
 assert detail['original']['size']>0 and {x['relation'] for x in detail['relationships']}=={'invoiced_against','supported_by_receipt'}
 assert client.get(f'/api/integration/v1/receipts/{rid}').status_code==401
 contract=client.get(f'/api/integration/v1/receipts/{rid}',headers={'X-NxZenAI-Integration-Key':'isolated-test-integration-key','X-Correlation-ID':'test-docflow-contract'});assert contract.status_code==200
 assert contract.json()['source_fingerprint']==hashlib.sha256((pathlib.Path(__file__).resolve().parents[1]/'samples/goods_receipt.txt').read_bytes()).hexdigest()
 mismatch=upload('invoice_mismatch.txt');assert mismatch.status_code==200,mismatch.text
 mid=mismatch.json()['id'];assert client.get(f'/api/documents/{mid}/match').json()['result']=='mismatch'
 assert reviewer.post(f'/api/documents/{mid}/review',json={'status':'approved'}).status_code==409
 assert upload('invoice_good.txt').status_code==409
 assert client.get('/api/export.csv').status_code==200

def test_unauthorized_review():
 other=TestClient(app)
 assert other.post('/api/documents/1/review',json={'status':'approved'}).status_code==401

def test_v3_evidence_dashboard_and_blocked_invoice():
 login()
 docs=client.get('/api/documents').json()
 good=next(d for d in docs if d['number']=='INV-2001')
 bad=next(d for d in docs if d['number']=='INV-2002')
 assert client.get('/api/dashboard').json()['approved_invoices']>=1
 assert 'Item:' in client.get(f'/api/documents/{good["id"]}/detail').json()['source_text']
 cmp=client.get(f'/api/documents/{good["id"]}/comparison').json()
 assert len(cmp['rows'])==2 and all(r['valid'] for r in cmp['rows'])
 assert not all(x['valid'] for x in client.get(f'/api/documents/{bad["id"]}/comparison').json()['rows'])
 reviewer=TestClient(app);assert reviewer.post('/api/auth/login',json={'username':'reviewer1','password':'StrongReviewerPassword2026!'}).status_code==200
 assert reviewer.post(f'/api/documents/{bad["id"]}/review',json={'status':'approved','note':'unsafe'}).status_code==409

def test_partial_invoice_with_cumulative_receipts():
    login()
    def upload_text(name,content):
        return client.post('/api/documents/upload',files={'file':(name,content.encode(),'text/plain')})
    po=upload_text('partial_po.txt','Purchase Order Number: PO-PARTIAL-1\nVendor: Example Industrial Supplies\nItem: PART-99 | Qty: 100 | Unit Price: 50\nTotal Amount: 5000')
    assert po.status_code==200,po.text
    reviewer=TestClient(app)
    assert reviewer.post('/api/auth/login',json={'username':'reviewer1','password':'StrongReviewerPassword2026!'}).status_code==200
    assert reviewer.post(f"/api/documents/{po.json()['id']}/review",json={'status':'approved','note':'Approved order'}).status_code==200
    grn=upload_text('partial_grn.txt','GRN Number: GRN-PARTIAL-1\nVendor: Example Industrial Supplies\nPO Ref: PO-PARTIAL-1\nItem: PART-99 | Qty: 60')
    assert grn.status_code==200,grn.text
    assert reviewer.post(f"/api/documents/{grn.json()['id']}/review",json={'status':'approved','note':'Checked receipt'}).status_code==200
    inv=upload_text('partial_inv1.txt','Invoice Number: INV-PARTIAL-1\nVendor: Example Industrial Supplies\nPO Ref: PO-PARTIAL-1\nItem: PART-99 | Qty: 40 | Unit Price: 50\nTotal Amount: 2000')
    assert inv.status_code==200,inv.text
    assert client.get(f"/api/documents/{inv.json()['id']}/match").json()['result']=='matched'
    assert reviewer.post(f"/api/documents/{inv.json()['id']}/review",json={'status':'approved','note':'Partial received'}).status_code==200
    inv2=upload_text('partial_inv2.txt','Invoice Number: INV-PARTIAL-2\nVendor: Example Industrial Supplies\nPO Ref: PO-PARTIAL-1\nItem: PART-99 | Qty: 30 | Unit Price: 50\nTotal Amount: 1500')
    assert inv2.status_code==200,inv2.text
    match=client.get(f"/api/documents/{inv2.json()['id']}/match").json()
    assert match['result']=='mismatch' and 'received' in match['reason']

def test_unapproved_po_wrong_supplier_and_role_rejection():
    login()
    def text(name,content):return client.post('/api/documents/upload',files={'file':(name,content.encode(),'text/plain')})
    po=text('unapproved-po.txt','Purchase Order Number: PO-UNAPPROVED\nVendor: Correct Supplier\nItem: U-1 | Qty: 10 | Unit Price: 5\nTotal Amount: 50')
    inv=text('unapproved-invoice.txt','Invoice Number: INV-UNAPPROVED\nVendor: Correct Supplier\nPO Ref: PO-UNAPPROVED\nItem: U-1 | Qty: 5 | Unit Price: 5\nTotal Amount: 25')
    assert client.get(f"/api/documents/{inv.json()['id']}/match").json()['result']=='unapproved_po'
    reviewer=TestClient(app);assert reviewer.post('/api/auth/login',json={'username':'reviewer1','password':'StrongReviewerPassword2026!'}).status_code==200
    assert reviewer.post(f"/api/documents/{inv.json()['id']}/review",json={'status':'approved','note':'Must fail'}).status_code==409
    rejected_po=text('rejected-po.txt','Purchase Order Number: PO-REJECTED\nVendor: Correct Supplier\nItem: R-1 | Qty: 10 | Unit Price: 5\nTotal Amount: 50')
    assert reviewer.post(f"/api/documents/{rejected_po.json()['id']}/review",json={'status':'rejected','note':'Order cancelled'}).status_code==200
    rejected_inv=text('rejected-invoice.txt','Invoice Number: INV-REJECTED\nVendor: Correct Supplier\nPO Ref: PO-REJECTED\nItem: R-1 | Qty: 5 | Unit Price: 5\nTotal Amount: 25')
    assert client.get(f"/api/documents/{rejected_inv.json()['id']}/match").json()['result']=='unapproved_po'
    assert reviewer.post(f"/api/documents/{rejected_inv.json()['id']}/review",json={'status':'approved','note':'Must fail'}).status_code==409
    assert reviewer.post(f"/api/documents/{po.json()['id']}/review",json={'status':'approved','note':'Approve correct PO'}).status_code==200
    bad=text('wrong-supplier-grn.txt','GRN Number: GRN-WRONG\nVendor: Wrong Supplier\nPO Ref: PO-UNAPPROVED\nItem: U-1 | Qty: 5')
    denied=reviewer.post(f"/api/documents/{bad.json()['id']}/review",json={'status':'approved','note':'Must fail'})
    assert denied.status_code==409 and 'supplier differs' in denied.json()['detail'].lower()
    bad_detail=client.get(f"/api/documents/{bad.json()['id']}/detail").json()
    assert bad_detail['document']['status']=='pending' and bad_detail['history']==[]
    good=text('valid-supplier-grn.txt','GRN Number: GRN-CORRECT\nVendor: Correct Supplier\nPO Ref: PO-UNAPPROVED\nItem: U-1 | Qty: 5')
    assert reviewer.post(f"/api/documents/{good.json()['id']}/review",json={'status':'approved','note':'Supplier verified'}).status_code==200
    good_detail=client.get(f"/api/documents/{good.json()['id']}/detail").json()
    assert good_detail['document']['status']=='approved' and good_detail['history'][0]['to_status']=='approved'
    assert client.post('/api/auth/users',json={'username':'uploader1','password':'StrongUploaderPassword2026!','role':'uploader'}).status_code==200
    uploader=TestClient(app);assert uploader.post('/api/auth/login',json={'username':'uploader1','password':'StrongUploaderPassword2026!'}).status_code==200
    assert uploader.post(f"/api/documents/{bad.json()['id']}/review",json={'status':'rejected','note':'Unauthorized'}).status_code==403
    assert uploader.get(f"/api/documents/{bad.json()['id']}/original").status_code==403

def test_normalized_duplicate_and_concurrent_partial_approval():
    login()
    duplicate='Invoice Number: inv-2001\nVendor:   Sri City Components Ltd  \nPO Ref: PO-1001\nItem: BRG-10 | Qty: 1 | Unit Price: 100\nTotal Amount: 100'
    assert client.post('/api/documents/upload',files={'file':('normalized-duplicate.txt',duplicate.encode(),'text/plain')}).status_code==409
    def text(name,number):
        body=f'Invoice Number: {number}\nVendor: Example Industrial Supplies\nPO Ref: PO-PARTIAL-1\nItem: PART-99 | Qty: 20 | Unit Price: 50\nTotal Amount: 1000'
        return client.post('/api/documents/upload',files={'file':(name,body.encode(),'text/plain')})
    a=text('race-a.txt','INV-RACE-A');b=text('race-b.txt','INV-RACE-B');assert a.status_code==b.status_code==200
    def approve(doc_id):
        x=TestClient(app);assert x.post('/api/auth/login',json={'username':'reviewer1','password':'StrongReviewerPassword2026!'}).status_code==200
        return x.post(f'/api/documents/{doc_id}/review',json={'status':'approved','note':'Concurrent check'}).status_code
    with ThreadPoolExecutor(max_workers=2) as pool:statuses=list(pool.map(approve,[a.json()['id'],b.json()['id']]))
    assert sorted(statuses)==[200,409]

def test_digital_pdf_extraction_uses_supported_pymupdf():
 login()
 pdf=fitz.open();page=pdf.new_page();page.insert_textbox(fitz.Rect(50,50,550,500),'Purchase Order Number: PO-PDF-DEPENDENCY\nVendor: Synthetic PDF Supplier\nItem: PDF-1 | Qty: 2 | Unit Price: 10.00\nTotal Amount: 20',fontsize=11)
 raw=pdf.tobytes();pdf.close()
 response=client.post('/api/documents/upload',files={'file':('dependency-check.pdf',raw,'application/pdf')})
 assert response.status_code==200,response.text
 assert response.json()['number']=='PO-PDF-DEPENDENCY'

def test_same_number_po_resolves_by_normalized_supplier():
 login()
 def text(name,body):return client.post('/api/documents/upload',files={'file':(name,body.encode(),'text/plain')})
 reviewer=TestClient(app);assert reviewer.post('/api/auth/login',json={'username':'reviewer1','password':'StrongReviewerPassword2026!'}).status_code==200
 po_a=text('same-a.txt','Purchase Order Number: PO-SAME-1\nVendor: Supplier Alpha\nItem: SAME-1 | Qty: 10 | Unit Price: 10\nTotal Amount: 100')
 po_b=text('same-b.txt','Purchase Order Number: PO-SAME-1\nVendor: =Supplier Beta\nItem: SAME-1 | Qty: 20 | Unit Price: 12\nTotal Amount: 240')
 assert po_a.status_code==po_b.status_code==200
 for po in (po_a,po_b):assert reviewer.post(f"/api/documents/{po.json()['id']}/review",json={'status':'approved','note':'Independent approval'}).status_code==200
 grn=text('same-grn.txt','GRN Number: GRN-SAME-B\nVendor: =Supplier Beta\nPO Ref: PO-SAME-1\nItem: SAME-1 | Qty: 7');assert grn.status_code==200
 assert reviewer.post(f"/api/documents/{grn.json()['id']}/review",json={'status':'approved','note':'Correct supplier receipt'}).status_code==200
 invoice=text('same-invoice.txt','Invoice Number: INV-SAME-B\nVendor: =Supplier Beta\nPO Ref: PO-SAME-1\nItem: SAME-1 | Qty: 7 | Unit Price: 12\nTotal Amount: 84');assert invoice.status_code==200
 match=client.get(f"/api/documents/{invoice.json()['id']}/match").json();assert match['result']=='matched' and match['po_id']==po_b.json()['id']
 comparison=client.get(f"/api/documents/{invoice.json()['id']}/comparison").json();assert comparison['po']['id']==po_b.json()['id'] and comparison['rows'][0]['po_price']==12
 exported=list(csv.DictReader(io.StringIO(client.get('/api/export.csv').text)));assert next(row for row in exported if row['id']==str(po_b.json()['id']))['vendor'].startswith("'=")

def test_structured_charges_reconcile_and_template_override(monkeypatch,tmp_path):
 login()
 body='Invoice Number: INV-CHARGES-1\nVendor: Pilot Supplier\nPO Ref: PO-CHARGES-1\nItem: TAX-1 | Qty: 2 | Unit Price: 100\nTax: 18\nFreight: 10\nDiscount: 5\nMisc Charges: 2\nTotal Amount: 225'
 parsed=__import__('app').extract(body,'charges.txt')
 assert parsed['financials']=={'subtotal':200.0,'tax':18.0,'tax_components':{'combined':18.0,'cgst':0.0,'sgst':0.0,'igst':0.0,'cess':0.0},'freight':10.0,'discount':5.0,'misc_charges':2.0,'reconciled_total':225.0,'extraction_method':'digital_text','extraction_confidence':1.0,'template_version':'builtin-v1'}
 bad=body.replace('Total Amount: 225','Total Amount: 224')
 assert client.post('/api/documents/upload',files={'file':('bad-charges.txt',bad.encode(),'text/plain')}).status_code==422
 template=tmp_path/'template.json';template.write_text('{"version":"pilot-1","fields":{"vendor":"Maker\\\\s*[:=]\\\\s*(.+)"}}')
 monkeypatch.setenv('NXZENAI_DOCFLOW_TEMPLATE_FILE',str(template))
 custom=body.replace('Vendor: Pilot Supplier','Maker: Pilot Supplier')
 assert __import__('app').extract(custom,'custom.txt')['financials']['template_version']=='pilot-1'

def test_indian_gst_components_and_decimal_reconciliation():
 extract=__import__('app').extract
 cgst_sgst='Invoice Number: INV-GST-1\nVendor: GST Supplier\nPO Ref: PO-GST-1\nItem: GST-1 | Qty: 1 | Unit Price: 21180\nCGST: 1906.20\nSGST: 1906.20\nFreight: 1250\nGrand Total: 26242.40'
 financials=extract(cgst_sgst,'cgst-sgst.txt')['financials']
 assert financials['subtotal']==21180.0 and financials['tax']==3812.4 and financials['freight']==1250.0 and financials['reconciled_total']==26242.4
 assert financials['tax_components']=={'combined':0.0,'cgst':1906.2,'sgst':1906.2,'igst':0.0,'cess':0.0}
 igst='Invoice Number: INV-IGST-1\nVendor: Interstate Supplier\nPO Ref: PO-IGST-1\nItem: GST-2 | Qty: 1 | Unit Price: 1000.01\nIGST: 180.00\nCess: 2.25\nTotal Amount: 1182.26'
 financials=extract(igst,'igst.txt')['financials']
 assert financials['tax']==182.25 and financials['reconciled_total']==1182.26
 assert financials['tax_components']=={'combined':0.0,'cgst':0.0,'sgst':0.0,'igst':180.0,'cess':2.25}

def test_grn_receipt_value_is_derived_only_from_approved_matching_po():
 login();reviewer=TestClient(app)
 assert reviewer.post('/api/auth/login',json={'username':'reviewer1','password':'StrongReviewerPassword2026!'}).status_code==200
 def text(name,body):return client.post('/api/documents/upload',files={'file':(name,body.encode(),'text/plain')})
 po=text('po-26071.txt','Purchase Order Number: PO-26071\nVendor: Receipt Value Supplier\nItem: RV-1 | Qty: 1 | Unit Price: 21180\nTotal Amount: 21180')
 assert reviewer.post(f"/api/documents/{po.json()['id']}/review",json={'status':'approved','note':'Price source approved'}).status_code==200
 grn=text('grn-26071.txt','GRN Number: GRN-26071\nVendor: Receipt Value Supplier\nPO Ref: PO-26071\nItem: RV-1 | Qty: 1')
 missing=text('grn-no-value.txt','GRN Number: GRN-NO-VALUE\nVendor: Unknown Supplier\nPO Ref: PO-NOT-AVAILABLE\nItem: UNKNOWN-1 | Qty: 1')
 documents=client.get('/api/documents').json()
 derived=next(x for x in documents if x['id']==grn.json()['id'])['receipt_value']
 unavailable=next(x for x in documents if x['id']==missing.json()['id'])['receipt_value']
 assert derived=={'label':'Derived receipt value','amount':21180.0,'derived':True}
 assert unavailable=={'label':'Not provided','amount':None,'derived':False}

def test_invalid_ambiguous_and_duplicate_tax_structures_are_rejected():
 extract=__import__('app').extract
 base='Invoice Number: INV-BAD-TAX\nVendor: GST Supplier\nPO Ref: PO-GST-1\nItem: GST-1 | Qty: 1 | Unit Price: 100\n{}\nTotal Amount: {}'
 cases=[
  ('CGST: 9\nSGST: 9','117.98'),
  ('Tax: 18\nCGST: 9\nSGST: 9','118'),
  ('IGST: 18\nCGST: 9\nSGST: 9','136'),
  ('CGST: 9','109'),
  ('Tax: 9\nTax: 9','118'),
  ('CGST: 9\nCGST: 9\nSGST: 9','127'),
  ('IGST: not-a-number','100'),
 ]
 for fields,total in cases:
  with pytest.raises(HTTPException) as error:extract(base.format(fields,total),'invalid-tax.txt')
  assert error.value.status_code==422

"""Optional synthetic setup for the three products with real integration contracts."""
from pathlib import Path
import os
import httpx
ROOT=Path(__file__).resolve().parent

def client(name,port):
    password=(ROOT/name/'.local_admin_credentials').read_text().split('Password: ',1)[1].strip()
    c=httpx.Client(base_url=f'http://127.0.0.1:{port}',timeout=15)
    r=c.post('/api/auth/login',json={'username':'admin','password':password});r.raise_for_status()
    return c

def main():
    reviewer_password=os.getenv('NXZENAI_DEMO_REVIEWER_PASSWORD')
    if not reviewer_password:
        raise SystemExit('Set NXZENAI_DEMO_REVIEWER_PASSWORD to a non-displayed local demo password.')
    doc=client('docflow',8101)
    user=doc.post('/api/auth/users',json={'username':'reviewer1','password':reviewer_password,'role':'reviewer'})
    if user.status_code not in (200,409):user.raise_for_status()
    doc_reviewer=httpx.Client(base_url='http://127.0.0.1:8101',timeout=15)
    doc_reviewer.post('/api/auth/login',json={'username':'reviewer1','password':reviewer_password}).raise_for_status()
    for filename in ['purchase_order.txt','goods_receipt.txt','invoice_good.txt','invoice_mismatch.txt']:
        with open(ROOT/'docflow/samples'/filename,'rb') as file:
            response=doc.post('/api/documents/upload',files={'file':(filename,file,'text/plain')})
        if response.status_code==409: print('DocFlow already contains:',filename);continue
        response.raise_for_status();print('DocFlow uploaded:',filename)
        if filename in ('purchase_order.txt','goods_receipt.txt'):
            document_id=response.json()['id']
            note='Synthetic purchase order authorized' if filename=='purchase_order.txt' else 'Synthetic receipt verified for local demonstration'
            doc_reviewer.post(f'/api/documents/{document_id}/review',json={'status':'approved','note':note}).raise_for_status()
    co=client('industrial-copilot',8102)
    with open(ROOT/'industrial-copilot/samples/production.csv','rb') as file:
        response=co.post('/api/production/upload',files={'file':('production.csv',file,'text/csv')})
    if response.status_code==409:print('Copilot production data already loaded')
    else:response.raise_for_status();print('Copilot production batch loaded')
    inv=client('inventoryiq',8103)
    response=inv.post('/api/demo/seed')
    if response.status_code==409:print('InventoryIQ catalog already seeded')
    else:response.raise_for_status();print('InventoryIQ synthetic SKUs loaded')
    preview=inv.get('/api/integrations/docflow/preview');preview.raise_for_status()
    if preview.json()['receipts']:
        grn=preview.json()['receipts'][0]
        response=inv.post('/api/integrations/docflow/import',json={'document_id':grn['id']})
        if response.status_code==409:print('GRN stock receipt already imported')
        else:response.raise_for_status();print('Approved DocFlow GRN imported to InventoryIQ:',response.json())
    user=inv.post('/api/auth/users',json={'username':'reviewer1','password':reviewer_password,'role':'reviewer'})
    if user.status_code not in (200,409):user.raise_for_status()
    print('\nSynthetic connected demo ready. Reviewer account: reviewer1 (password was not displayed or logged).')
    print('No real industrial documents or confidential customer data are needed.')
if __name__=='__main__':main()

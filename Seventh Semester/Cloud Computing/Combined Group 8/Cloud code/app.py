import streamlit as st
from cryptography.fernet import Fernet, InvalidToken
from datetime import datetime
import csv
import io

ROLES = {'student': {'read_own_grade'}, 'faculty': {'update_assigned_grade'}, 'finance': {'process_fee'}, 'admin': {'manage_infrastructure'}, 'service': {'write_registration'}}
ACTIONS = sorted(set().union(*ROLES.values()))
RULES = {('Internet','Web',443), ('Web','Application',8443), ('Application','Database',5432)}

def allowed(role, action, scoped):
    return bool(scoped and action in ROLES.get(role, set()))

def network_allowed(source, destination, port, protocol):
    return protocol == 'TCP' and (source, destination, port) in RULES

def encryption_tests(cipher, token, original):
    correct = cipher.decrypt(token) == original
    def rejects(c, t):
        try:
            c.decrypt(t)
            return False
        except InvalidToken:
            return True
    altered = bytearray(token)
    altered[20] = ord('A') if altered[20] != ord('A') else ord('B')
    return {'Correct key restores original': correct, 'Wrong key rejected': rejects(Fernet(Fernet.generate_key()), token), 'Tampered token rejected': rejects(cipher, bytes(altered))}

def self_test():
    cases = [('student','read_own_grade',True,True),('student','read_own_grade',False,False),('student','update_assigned_grade',True,False),('faculty','update_assigned_grade',True,True),('finance','process_fee',True,True),('admin','read_own_grade',True,False),('service','write_registration',True,True),('unknown','read_own_grade',True,False),('faculty','update_assigned_grade',False,False)]
    rb = [(r,a,s,allowed(r,a,s)==e) for r,a,s,e in cases]
    c = Fernet(Fernet.generate_key()); p = b'student_id,grade\nTEST-001,A\n'
    enc = encryption_tests(c,c.encrypt(p),p)
    net = [(s,d,p,network_allowed(s,d,p,'TCP')==e) for s,d,p,e in [('Internet','Web',443,True),('Web','Application',8443,True),('Application','Database',5432,True),('Internet','Database',5432,False),('Internet','Web',22,False)]]
    return rb, enc, net

def log(area, event, outcome):
    st.session_state.logs.append({'Time': datetime.now().strftime('%H:%M:%S'), 'Control':area,'Event':event,'Outcome':outcome})

def main():
    st.set_page_config(page_title='University Cloud Security', page_icon='🛡️',layout='wide')
    st.markdown('''<style>[data-testid="stMetric"]{border:1px solid #64748b55;border-radius:14px;padding:16px;} .hero{padding:26px;border-radius:18px;background:linear-gradient(110deg,#14213d,#3448a6);color:white;margin-bottom:20px}.hero h1{color:white;margin:0}.hero p{color:#dbeafe;margin:8px 0 0}</style>''',unsafe_allow_html=True)
    if 'logs' not in st.session_state: st.session_state.logs=[]
    st.sidebar.title('🛡️ Cloud Security Lab')
    page=st.sidebar.radio('Navigation',['Overview','Identity & Access','Encryption Lab','Network Security','Audit Logs'])
    st.sidebar.caption('CCP • Local educational simulation • Synthetic data only')
    st.markdown('<div class="hero"><h1>University Cloud Security</h1><p>Identity · Data protection · Network segmentation · Monitoring</p></div>',unsafe_allow_html=True)
    if page=='Overview':
        st.subheader('Security control verification')
        st.info('This local lab models authorization and network rules and performs real Fernet encryption. It is not a deployed cloud service.')
        if st.button('Run all security tests',type='primary'):
            st.session_state.tests=self_test()
            rb,en,net=st.session_state.tests
            log('Self-test','Executed RBAC, encryption and network test suites','PASS' if all(x[3] for x in rb+net) and all(en.values()) else 'FAIL')
        if 'tests' in st.session_state:
            rb,en,net=st.session_state.tests
            a,b,c=st.columns(3)
            a.metric('RBAC tests',f'{sum(x[3] for x in rb)}/{len(rb)}')
            b.metric('Encryption tests',f'{sum(en.values())}/{len(en)}')
            c.metric('Network tests',f'{sum(x[3] for x in net)}/{len(net)}')
            with st.expander('Detailed test evidence'):
                st.table([{'Role':r,'Action':a,'In scope':s,'Test':'PASS' if ok else 'FAIL'} for r,a,s,ok in rb])
                st.table([{'Test':k,'Result':'PASS' if v else 'FAIL'} for k,v in en.items()])
                st.table([{'Source':s,'Destination':d,'Port':p,'Test':'PASS' if ok else 'FAIL'} for s,d,p,ok in net])
        else: st.caption('Run tests to generate live results.')
        st.subheader('Layered security design')
        a,b,c=st.columns(3)
        a.markdown('**Identity**\n\nLeast privilege and scoped authorization.')
        b.markdown('**Data**\n\nAuthenticated symmetric encryption.')
        c.markdown('**Network**\n\nTier segmentation and default deny.')
    elif page=='Identity & Access':
        st.subheader('RBAC policy evaluator')
        a,b=st.columns(2)
        role=a.selectbox('Authenticated role',list(ROLES)+['unknown'])
        action=b.selectbox('Requested permission',ACTIONS,index=ACTIONS.index('read_own_grade'))
        scope=st.checkbox('Resource within authorized scope',value=True)
        if st.button('Evaluate access',type='primary'):
            ok=allowed(role,action,scope)
            (st.success if ok else st.error)('ACCESS GRANTED' if ok else 'ACCESS DENIED')
            st.write('Both policy conditions satisfied.' if ok else 'Outside authorized scope.' if not scope else 'Role lacks the requested permission.')
            log('IAM',f'{role}: {action}; scope={scope}','ALLOW' if ok else 'DENY')
        st.table([{'Role':r,'Permitted action':', '.join(a)} for r,a in ROLES.items()])
        st.caption('Scope is a simulated input; production systems derive it from trusted identity and resource attributes. No real authentication or MFA is performed.')
    elif page=='Encryption Lab':
        st.subheader('Authenticated encryption laboratory')
        plaintext=st.text_area('Synthetic plaintext only','student_id,grade\nTEST-001,A\n')
        if st.button('Encrypt data',type='primary'):
            cipher=Fernet(Fernet.generate_key()); original=plaintext.encode(); token=cipher.encrypt(original)
            st.session_state.enc=(cipher,token,original)
            log('Encryption','Generated ephemeral key and encrypted synthetic data','SUCCESS')
        if 'enc' in st.session_state:
            cipher,token,original=st.session_state.enc
            st.caption('Current encrypted token (key is not displayed or exported)')
            st.code(token.decode(),language=None)
            st.download_button('Download encrypted sample',token,'sample.enc')
            a,b,c=st.columns(3)
            if a.button('Decrypt with correct key'):
                restored=cipher.decrypt(token)
                st.success('Decryption successful' if restored==original else 'Data mismatch')
                st.code(restored.decode(),language=None)
                log('Encryption','Correct key decryption','PASS' if restored==original else 'FAIL')
            if b.button('Test wrong key'):
                ok=encryption_tests(cipher,token,original)['Wrong key rejected']
                (st.success if ok else st.error)('Wrong key rejected' if ok else 'Wrong key accepted')
                log('Encryption','Wrong key test','PASS' if ok else 'FAIL')
            if c.button('Test tampering'):
                ok=encryption_tests(cipher,token,original)['Tampered token rejected']
                (st.success if ok else st.error)('Tampered token rejected' if ok else 'Tampered token accepted')
                log('Encryption','Tampered token test','PASS' if ok else 'FAIL')
            if st.button('Discard key and token'):
                del st.session_state.enc; log('Encryption','Discarded session key and token','SUCCESS'); st.rerun()
        st.caption('Actual Fernet encryption; temporary key held in session memory. Downloaded ciphertext becomes unrecoverable once that key is discarded. This is not cloud KMS or secure memory erasure.')
    elif page=='Network Security':
        st.subheader('Three-tier firewall policy simulator')
        st.markdown('**Internet** → **Public web tier** → **Private application tier** → **Restricted database tier**')
        st.table([{'Source':s,'Destination':d,'Protocol':'TCP','Port':p,'Action':'ALLOW'} for s,d,p in sorted(RULES)])
        st.caption('All other new connections are denied. TCP 8443 is an illustrative internal application port chosen for this lab.')
        a,b,c,d=st.columns(4)
        source=a.selectbox('Source',['Internet','Web','Application','Database'])
        dest=b.selectbox('Destination',['Web','Application','Database','Internet'])
        port=c.number_input('Destination port',1,65535,443)
        protocol=d.selectbox('Protocol',['TCP','UDP'])
        if st.button('Evaluate connection',type='primary'):
            ok=network_allowed(source,dest,port,protocol)
            (st.success if ok else st.error)('CONNECTION ALLOWED' if ok else 'CONNECTION BLOCKED — default deny')
            log('Network',f'{source} → {dest} {protocol}/{port}','ALLOW' if ok else 'DENY')
        st.caption('Policy simulation only: no packets are sent, no firewall is configured, and return traffic, routing, egress and management paths are not modeled.')
    else:
        st.subheader('Session security audit logs')
        st.caption('Generated by actual dashboard interactions; ephemeral session records, not production cloud audit logs.')
        logs=st.session_state.logs
        if logs:
            st.dataframe(logs[::-1],use_container_width=True,hide_index=True)
            buf=io.StringIO(); writer=csv.DictWriter(buf,fieldnames=['Time','Control','Event','Outcome']); writer.writeheader(); writer.writerows(logs)
            st.download_button('Export audit evidence',buf.getvalue(),'security_audit.csv','text/csv')
            if st.button('Clear session logs'): st.session_state.logs=[]; st.rerun()
        else: st.info('No events yet. Run a test or evaluate a policy to generate logs.')

if __name__=='__main__':
    main()

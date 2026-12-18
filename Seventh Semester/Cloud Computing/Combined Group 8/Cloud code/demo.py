from pathlib import Path
from cryptography.fernet import Fernet, InvalidToken
from tempfile import TemporaryDirectory

# Application-level RBAC simulation: synthetic identities, no cloud connection.
roles = {'student': {'read_own_grade'}, 'faculty': {'update_assigned_grade'}, 'finance': {'process_fee'}, 'admin': {'manage_infrastructure'}, 'service': {'write_registration'}}
def allowed(role, action, scoped=True):
    return scoped and action in roles.get(role, set())
print('DEMO 1: Role-based access (local simulation)')
for role, action, scope, expected in [('student','read_own_grade',True,True),('student','read_own_grade',False,False),('student','update_assigned_grade',True,False),('faculty','update_assigned_grade',True,True),('finance','process_fee',True,True),('admin','read_own_grade',True,False),('service','write_registration',True,True)]:
    result = allowed(role,action,scope)
    assert result == expected
    print(f'{role:8} {action:24} in_scope={str(scope):5} -> {"ALLOW" if result else "DENY"}')
print('\nDEMO 2: Authenticated file encryption (Fernet)')
with TemporaryDirectory() as tmp:
    folder = Path(tmp)
    plaintext = b'student_id,grade\nTEST-001,A\n'
    (folder/'sample.csv').write_bytes(plaintext)
    key = Fernet.generate_key() # ephemeral key, never printed or stored in the ZIP
    cipher = Fernet(key)
    encrypted = cipher.encrypt((folder/'sample.csv').read_bytes())
    (folder/'sample.enc').write_bytes(encrypted)
    print('Plaintext:', plaintext.decode().strip().replace('\n',' | '))
    print('Ciphertext sample:', encrypted[:65].decode()+'...')
    decrypted = cipher.decrypt((folder/'sample.enc').read_bytes())
    assert decrypted == plaintext
    print('Correct key restores original: PASS')
    try:
        Fernet(Fernet.generate_key()).decrypt(encrypted)
        raise AssertionError('Wrong key accepted')
    except InvalidToken:
        print('Wrong key rejected: PASS')
    altered = bytearray(encrypted); altered[20] = ord('A') if altered[20] != ord('A') else ord('B')
    try:
        cipher.decrypt(bytes(altered))
        raise AssertionError('Tampered token accepted')
    except InvalidToken:
        print('Tampered ciphertext rejected: PASS')
print('All tests passed. Temporary files removed.')

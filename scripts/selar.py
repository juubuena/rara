"""Lacra a lista de promoters com a chave pública (scripts/promoters_pub.pem), sem precisar da senha do painel.
Só a atualização automática do GitHub abre: a chave privada fica em data/promoters_key.enc.json, trancada com a senha.
Uso: selar.py fechar <promoters.json> <saida.sealed.json>
     selar.py abrir <entrada.sealed.json> <chave_privada.pem> <saida.json>"""
import base64, json, os, sys
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
OAEP = padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None)
b, u = (lambda x: base64.b64encode(x).decode()), base64.b64decode
AQUI = os.path.dirname(os.path.abspath(__file__))
if sys.argv[1] == "fechar":
    dados = json.dumps(json.load(open(sys.argv[2])), ensure_ascii=False).encode()
    pub = serialization.load_pem_public_key(open(os.path.join(AQUI, "promoters_pub.pem"), "rb").read())
    k, iv = AESGCM.generate_key(256), os.urandom(12)
    json.dump({"v": 1, "chave": b(pub.encrypt(k, OAEP)), "iv": b(iv), "dados": b(AESGCM(k).encrypt(iv, dados, None))}, open(sys.argv[3], "w"))
else:
    env = json.load(open(sys.argv[2]))
    priv = serialization.load_pem_private_key(open(sys.argv[3], "rb").read(), password=None)
    k = priv.decrypt(u(env["chave"]), OAEP)
    open(sys.argv[4], "wb").write(AESGCM(k).decrypt(u(env["iv"]), u(env["dados"]), None))

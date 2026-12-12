# Escreve o menu (nomes e descrições, sem preços) dentro das páginas /menu/, /en/menu/ e /zh/menu/,
# entre as marcas <!--menu-estatico--> e <!--/menu-estatico-->, para os motores de pesquisa verem os pratos
# e para a página não ficar vazia se a ligação ao servidor falhar. Os preços continuam a chegar do Loyverse
# pelo JavaScript da página, por isso nunca ficam desactualizados aqui.
# Uso: python3 menu_estatico.py <pasta do site> [ficheiro.json com a resposta de menuPublico]
# Sem ficheiro, vai buscar o menu ao servidor com a chave pública que está na própria página.
import sys, os, re, json, html, urllib.request

SITE = sys.argv[1]
PAGS = ['menu/index.html', 'en/menu/index.html', 'zh/menu/index.html']
MARCA = re.compile(r'<!--menu-estatico-->.*?<!--/menu-estatico-->', re.S)

def menu():
    if len(sys.argv) > 2: return json.load(open(sys.argv[2], encoding='utf-8'))
    pt = open(os.path.join(SITE, PAGS[0]), encoding='utf-8').read()
    api = re.search(r'var API = "([^"]+)"', pt).group(1); k = re.search(r'var CHAVE = "([^"]+)"', pt).group(1)
    rq = urllib.request.Request(api, data=json.dumps({'p_fn': 'menuPublico', 'p_args': []}).encode(), method='POST',
        headers={'apikey': k, 'Authorization': 'Bearer ' + k, 'Content-Type': 'application/json'})
    return json.load(urllib.request.urlopen(rq, timeout=40))

def limpa(s):
    # igual à função limpa() da página: sem travessões, aspas angulares, reticências nem pontos médios
    s = '' if s is None else str(s)
    s = re.sub(r'(\d)\s*[–—]\s*(\d)', r'\1-\2', s)
    s = re.sub(r'\s+[–—]\s+([^–—]+)$', r' (\1)', s)
    s = re.sub(r'[–—]', '-', s); s = re.sub(r'[«»“”]', '"', s)
    return re.sub(r'\s·\s', ', ', s.replace('…', '...'))
def esc(s): return html.escape(limpa(s), quote=True)

def bloco(M, L):
    def campo(o, k): return (L != 'pt' and o.get(k + '_' + L)) or (L == 'zh' and o.get(k + '_en')) or o.get(k) or ''
    g = 'comida'; out = []; n = 0
    for s in M.get('menu') or []:
        nome = s.get('nome') or ''
        if g == 'comida' and re.search(r'sumo|bebida|refresco|mocktail', nome, re.I): g = 'bebidas'
        if g != 'vinhos' and re.search(r'vinho|espumante|champanhe', nome, re.I): g = 'vinhos'
        itens = [it for it in (s.get('itens') or []) if it and it.get('nome')]
        if not itens: continue
        lis = []
        for it in itens:
            v = it.get('vivino') if isinstance(it.get('vivino'), dict) else None
            sub = ', '.join(x for x in ((campo(v, 'regiao'), v.get('castas')) if v else ()) if x)
            t = '<span class="linha"><span class="nome">' + esc(campo(it, 'nome')) + ('<span class="pt-nome" lang="pt">' + esc(it['nome']) + '</span>' if L == 'zh' else '') + '</span></span>'
            if sub: t += '<span class="sub">' + esc(sub) + '</span>'
            if it.get('descricao'): t += '<span class="desc">' + esc(campo(it, 'descricao')) + '</span>'
            lis.append('<li><div class="it"><span>' + t + '</span></div></li>'); n += 1
        out.append('<section class="sec" data-g="' + g + '"><h2>' + esc(campo(s, 'nome')) + '</h2><ul class="itens">' + ''.join(lis) + '</ul></section>')
    return '\n'.join(out), n

M = menu()
assert isinstance(M, dict) and isinstance(M.get('menu'), list) and len(M['menu']) > 5, 'resposta do menu inesperada'
for p in PAGS:
    f = os.path.join(SITE, p); s = open(f, encoding='utf-8').read()
    assert len(MARCA.findall(s)) == 1, (p, 'marcas do menu escrito em falta')
    L = re.search(r'<html lang="([a-z]{2})', s).group(1)
    b, n = bloco(M, L); assert n > 50, (p, n)
    novo = MARCA.sub(lambda _: '<!--menu-estatico-->\n' + b + '\n<!--/menu-estatico-->', s)
    if novo != s: open(f, 'w', encoding='utf-8').write(novo)
    print(p, L, n, 'artigos', 'actualizado' if novo != s else 'igual')

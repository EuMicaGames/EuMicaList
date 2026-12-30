"""Risca no README os repositórios que sumiram do GitHub (e desfaz se voltarem)."""
import json, os, re, sys, urllib.error, urllib.request

LINHA = re.compile(r'^\| (?:~~)?(?:<img [^>]+>&nbsp;)?\[[^\]]+\]\(https://github\.com/([\w.-]+/[\w.-]+?)/?\)')

def status(repo):
    """True = no ar, False = removido ou bloqueado, None = não deu para saber."""
    headers = {'User-Agent': 'eumicalist'}
    if os.getenv('GITHUB_TOKEN'):
        headers['Authorization'] = 'Bearer ' + os.environ['GITHUB_TOKEN']
    try:
        req = urllib.request.Request(f'https://api.github.com/repos/{repo}', headers=headers)
        urllib.request.urlopen(req, timeout=30)
        return True
    except urllib.error.HTTPError as e:
        if e.code in (404, 451):
            return False
        if e.code == 403 and 'access blocked' in e.read().decode('utf-8', 'ignore').lower():
            return False
        return None
    except Exception:
        return None

def marcar(texto, vivo):
    limpo = re.sub(r'^~~(.*)~~$', r'\1', texto)
    return limpo if vivo else f'~~{limpo}~~'

def atualizar(md, consultar):
    linhas, mortos, total = md.split('\n'), [], 0
    for i, linha in enumerate(linhas):
        m = LINHA.match(linha)
        if not m:
            continue
        total += 1
        vivo = consultar(m[1])
        if vivo is None:
            continue
        if not vivo:
            mortos.append(m[1])
        celulas = linha[2:-2].split(' | ')
        for n in (0, 2):  # nome e descrição
            celulas[n] = marcar(celulas[n], vivo)
        linhas[i] = '| ' + ' | '.join(celulas) + ' |'
    # proteção: muitos "mortos" de uma vez indica problema no token ou na API
    if total and len(mortos) > total * 0.3:
        sys.exit('Falhas demais; README não foi alterado.')
    return '\n'.join(linhas), mortos

if __name__ == '__main__':
    with open('README.md', encoding='utf-8') as f:
        original = f.read()
    novo, mortos = atualizar(original, status)
    print('Fora do ar:', mortos or 'nenhum')
    if novo != original:
        with open('README.md', 'w', encoding='utf-8') as f:
            f.write(novo)

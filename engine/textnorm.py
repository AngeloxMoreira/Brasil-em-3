"""Normalização de texto para a voz e para a conferência por transcrição."""
import re, unicodedata
from num2words import num2words

# siglas e palavras que a voz erra -> como escrever para soar certo
PRON = {
    r"\bONU\b": "ônu", r"\bIDH\b": "i dê agá", r"\bSTF\b": "ésse tê éfe", r"\bPSG\b": "pê ésse gê", r"\bSTJ\b": "ésse tê jóta",
    r"\bTSE\b": "tê ésse é", r"\bPF\b": "pê éfe", r"\bPECs\b": "péquis", r"\bPEC\b": "péqui", r"\bCPI\b": "cê pê í",
    r"\bINSS\b": "í ene ésse ésse", r"\bFGTS\b": "éfe gê tê ésse", r"\bIBGE\b": "í bê gê é", r"\bPIB\b": "píbi", r"\bEUA\b": "Estados Unidos",
    r"\bMEC\b": "méqui", r"\bSUS\b": "sus", r"\bPL\b": "pê éle", r"\bPT\b": "pê tê", r"\bMDB\b": "ême dê bê",
    r"\bPSD\b": "pê ésse dê", r"\bUnião Europeia\b": "União Europeia", r"\bOMS\b": "ó ême ésse",
    r"\btrave\b": "trávi", r"\bBrasil em 3\b": "Brasil em três", r"\bSérie B\b": "Série bê", r"\bCPFs\b": "cê pê efes", r"\bCPF\b": "cê pê éfe", r"\bBB\b": "bê bê", r"\bAlckmin\b": "Alquimin", r"\bPRF\b": "pê érre éfe",
    r"\b6x1\b": "seis por um", r"\b5x2\b": "cinco por dois", r"\b12x36\b": "doze por trinta e seis", r"\bCEO\b": "ci í ôu",
    r"\bPSOL\b": "pissól", r"\bPDT\b": "pê dê tê", r"\bABI\b": "a bê í", r"\bAGU\b": "a gê u", r"\bCNI\b": "cê ene í", r"\bCNC\b": "cê ene cê", r"\bPGR\b": "pê gê érre",
    r"\bNIS\b": "nís", r"\bPP\b": "pê pê", r"\bBPC\b": "bê pê cê", r"\bMDS\b": "ême dê ésse", r"\bEl Niño\b": "El Ninho",
    r"\bsplit payment\b": "splíti pêiment", r"\bBYD\b": "bi uai dí", r"\bno X\b": "no xis",
    r"\bAbin\b": "abín", r"\bFBI\b": "éfe bê í", r"\bAbic\b": "abíqui", r"\bBoatos\.org\b": "Boatos ponto órg", r"\bInmet\b": "inméti", r"\bApac\b": "apáqui",
    r"\bLCI\b": "éle cê í", r"\bLCA\b": "éle cê á", r"\bCSLL\b": "cê ésse éle éle", r"\bbig techs\b": "bíg téquis", r"\bBig techs\b": "Bíg téquis",
    r"\bdeepfakes?\b": "dípfeiqui", r"\bDeepfakes?\b": "Dípfeiqui", r"\bINPC\b": "í ene pê cê",
    r"\bECA\b": "éca", r"\bMEIs\b": "mêis", r"\bMEI\b": "mêi", r"\bJair\b": "Jaír", r"\bPezzolano\b": "Pezolano", r"\bTrabzonspor\b": "Trábizonspor", r"\bTottenham\b": "Tótenam", r"\bSalah\b": "Salá",
    r"\bBBC\b": "bê bê cê", r"\bCBS\b": "cê bê ésse", r"\bIBS\b": "í bê ésse", r"\bIPI\b": "í pê í", r"\bDAS\b": "dás",r"\bPIS\b": "pís", r"\bCofins\b": "cofíns", r"\bCNH\b": "cê ene agá", r"\bIPVA\b": "í pê vê á", r"\bTr[aâ]mpi?\b": "Trump", r"\bDatafolha\b": "Data Fôlha",
}

# números antes de substantivo feminino: "42 horas" -> "quarenta e duas horas"
_FEM = r"(horas?|semanas?|vezes|pessoas|folgas|parcelas|famílias|empresas|compras)"

def _fem(t):
    t = re.sub(r"\bdois(\s+(?:mil\s+)?" + _FEM + r")\b", r"duas\1", t, flags=re.I)
    t = re.sub(r"\bum(\s+(?:mil\s+)?" + _FEM + r")\b", r"uma\1", t, flags=re.I)
    return t

def _num_words(m):
    s = m.group(0)
    try:
        if "," in s:
            a, b = s.split(",", 1)
            a = a.replace(".", "")
            lead = len(b) - len(b.lstrip("0"))
            return f"{num2words(int(a), lang='pt_BR')} vírgula " + ("zero " * lead) + (num2words(int(b), lang='pt_BR') if b.strip("0") else "")
        return num2words(int(s.replace(".", "")), lang="pt_BR")
    except Exception:
        return s

def spoken(text):
    """texto que vai para a voz: siglas e números por extenso"""
    t = text
    for k, v in PRON.items():
        t = re.sub(k, v, t)
    t = re.sub(r"R\$\s?(\d[\d\.]*(?:,\d+)?)(\s?(?:milhões|milhão|bilhões|bilhão|trilhões|trilhão|mil)\b)?",
               lambda m: (lambda n, k: f"{n}{k} reais" if (not k or k.strip() == "mil") else f"{n}{k} de reais")(re.sub(r",00$", "", m.group(1)), m.group(2) or ""), t)
    t = re.sub(r"(\d+)º", lambda m: num2words(int(m.group(1)), to="ordinal", lang="pt_BR"), t)
    t = re.sub(r"(\d+)ª", lambda m: num2words(int(m.group(1)), to="ordinal", lang="pt_BR")[:-1] + "a", t)
    t = re.sub(r"(\d[\d\.]*(?:,\d+)?)\s?%", lambda m: m.group(1) + " por cento", t)
    t = re.sub(r"\d[\d\.]*(?:,\d+)?", _num_words, t)
    t = _fem(t)
    return re.sub(r"\s+", " ", t).strip()

def plain(s):
    s = unicodedata.normalize("NFKD", s.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9 ]", " ", s)

def words_for_check(s):
    """converte números da transcrição em palavras e normaliza, para comparar com o esperado"""
    s = re.sub(r"(\d)\s+([.,]\d{3})", r"\1\2", s)  # o ASR separa "3 .500" em duas palavras
    for k, v in PRON.items():
        s = re.sub(k, v, s, flags=re.I)
    s = re.sub(r"(\d+)º", lambda m: num2words(int(m.group(1)), to="ordinal", lang="pt_BR"), s)
    s = re.sub(r"(\d[\d\.]*(?:,\d+)?)\s?%", lambda m: m.group(1) + " por cento", s)
    s = re.sub(r"\d[\d\.]*(?:,\d+)?", _num_words, s)
    s = _fem(s)
    w = plain(s).split()
    alias = {"penalty": "penalti", "areas": "arias", "para": "pra", "esta": "ta", "estao": "tao", "alquimim": "alquimin", "alkemin": "alquimin", "alcmin": "alquimin", "alkmin": "alquimin", "alckmin": "alquimin", "alquemin": "alquimin"}
    return [alias.get(x, x) for x in w]

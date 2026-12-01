# já arrumado
import re
import requests
from django.db import IntegrityError, transaction
from django.core.cache import cache
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from geopy.geocoders import Nominatim
from geopy.distance import geodesic
from .models import Paciente
from hospital.models import PlanoSaude, ExameEspecifico, Hospital


def _calcular_distancias_hospitais(paciente, hospitais_qs):
    distancias = {h.id: None for h in hospitais_qs}

    if not paciente or not (paciente.rua or paciente.cep or paciente.cidade):
        return distancias

    try:
        geolocator = Nominatim(user_agent="app_saude_baixada_santista", timeout=5)
        if paciente.rua:
            endereco_busca = f"{paciente.rua}, {paciente.cidade or 'Santos'}, SP, Brasil"
        elif paciente.cep:
            endereco_busca = f"{paciente.cep}, Brasil"
        else:
            endereco_busca = f"{paciente.cidade}, SP, Brasil"

        local_paciente = geolocator.geocode(endereco_busca)
        if not local_paciente:
            return distancias

        ponto_paciente = (local_paciente.latitude, local_paciente.longitude)
        for h in hospitais_qs:
            if h.latitude is not None and h.longitude is not None:
                dist = geodesic(ponto_paciente, (h.latitude, h.longitude)).km
                distancias[h.id] = round(dist, 1)
    except Exception:
        pass

    return distancias

def _obter_ponto_paciente(paciente):
    if not paciente or not (paciente.rua or paciente.cep or paciente.cidade):
        return None

    if paciente.rua:
        endereco_busca = f"{paciente.rua}, {paciente.cidade or 'Santos'}, SP, Brasil"
    elif paciente.cep:
        endereco_busca = f"{paciente.cep}, Brasil"
    else:
        endereco_busca = f"{paciente.cidade}, SP, Brasil"

    chave_cache = f"geo_paciente_{paciente.id}_{endereco_busca}"
    ponto_cache = cache.get(chave_cache)
    if ponto_cache:
        return ponto_cache

    try:
        geolocator = Nominatim(user_agent="app_saude_baixada_santista_v2", timeout=8)
        local = geolocator.geocode(endereco_busca)
        if local:
            ponto = (local.latitude, local.longitude)
            cache.set(chave_cache, ponto, timeout=60 * 60 * 24)  # guarda por 24h
            return ponto
    except Exception:
        pass

    return None


def _calcular_distancias_hospitais(paciente, hospitais_qs):
    distancias = {h.id: None for h in hospitais_qs}
    ponto_paciente = _obter_ponto_paciente(paciente)

    if not ponto_paciente:
        return distancias

    for h in hospitais_qs:
        if h.latitude is not None and h.longitude is not None:
            dist = geodesic(ponto_paciente, (float(h.latitude), float(h.longitude))).km
            distancias[h.id] = round(dist, 1)

    return distancias

def menu_vitrine(request):
    return render(request, 'index.html')


@login_required(login_url='pagina_login')
def menu_painel(request):
    paciente = Paciente.objects.filter(usuario=request.user).first()

    hospitais_para_voce = Hospital.objects.none()
    if paciente and paciente.plano_de_saude:
        hospitais_para_voce = Hospital.objects.filter(
            Q(planos_aceitos=paciente.plano_de_saude)
        ).distinct()[:6]
    else:
        hospitais_para_voce = Hospital.objects.all()[:6]

    cidades_baixada = [
        'Santos', 'São Vicente', 'Praia Grande', 'Guarujá',
        'Bertioga', 'Peruíbe', 'Cubatão', 'Itanhaém', 'Mongaguá'
    ]

    hospitais_para_voce_list = list(hospitais_para_voce)
    hospitais_por_cidade = {}
    todos_ids = {h.id for h in hospitais_para_voce_list}
    todos_hospitais = list(hospitais_para_voce_list)

    for cidade in cidades_baixada:
        qs_cidade = list(Hospital.objects.filter(cidade__iexact=cidade))
        hospitais_por_cidade[cidade] = qs_cidade
        for h in qs_cidade:
            if h.id not in todos_ids:
                todos_ids.add(h.id)
                todos_hospitais.append(h)

    distancias_map = _calcular_distancias_hospitais(paciente, todos_hospitais)
    for h in todos_hospitais:
        h.distancia_km = distancias_map.get(h.id)

    context = {
        'planos': PlanoSaude.objects.all(),
        'exames': ExameEspecifico.objects.all(),
        'paciente': paciente,
        'hospitais_para_voce': hospitais_para_voce_list,
        'hospitais_por_cidade': hospitais_por_cidade,
    }
    return render(request, 'menu2.html', context)


def _cpf_valido_backend(cpf_texto):
    cpf_limpo = re.sub(r'\D', '', str(cpf_texto or ''))
    if len(cpf_limpo) != 11 or cpf_limpo == cpf_limpo[0] * 11:
        return False

    def digito(base, peso):
        soma = sum(int(d) * (peso - i) for i, d in enumerate(base))
        resto = (soma * 10) % 11
        return 0 if resto in (10, 11) else resto

    d1 = digito(cpf_limpo[:9], 10)
    d2 = digito(cpf_limpo[:10], 11)
    return cpf_limpo[9] == str(d1) and cpf_limpo[10] == str(d2)


def login_view(request):
    if request.method == "POST":
        email_digitado = (request.POST.get('email') or '').strip().lower()
        senha_digitada = request.POST.get('senha') or ''

        try:
            user = User.objects.get(email__iexact=email_digitado)
            user_autenticado = authenticate(request, username=user.username, password=senha_digitada)

            if user_autenticado is not None:
                login(request, user_autenticado)
                return redirect('home_privada')
            else:
                messages.error(
                    request,
                    "Conta não encontrada, email ou senha errados. Não tem conta? Faça cadastro."
                )

        except User.DoesNotExist:
            messages.error(
                request,
                "Conta não encontrada, email ou senha errados. Não tem conta? Faça cadastro."
            )

    return render(request, 'login.html')


def cadastro_view(request):
    if request.method == "POST":
        nome_digitado = (request.POST.get('nome') or '').strip()
        cpf_digitado = (request.POST.get('cpf') or '').strip()
        cpf_digitos = re.sub(r'\D', '', cpf_digitado)
        email_digitado = (request.POST.get('email') or '').strip().lower()
        senha_digitada = request.POST.get('senha') or ''

        contexto_form = {
            'nome_preenchido': nome_digitado,
            'cpf_preenchido': cpf_digitado,
            'email_preenchido': email_digitado,
        }

        if not _cpf_valido_backend(cpf_digitado):
            messages.error(request, "CPF inválido, coloque um CPF válido para prosseguir.")
            return render(request, 'cadastro.html', contexto_form)

        cpf_ja_cadastrado = Paciente.objects.filter(
            Q(cpf=cpf_digitado) | Q(cpf=cpf_digitos)
        ).exists()
        if cpf_ja_cadastrado:
            messages.error(
                request,
                "Este CPF já está cadastrado. Se deseja entrar, vá para a página de login."
            )
            return render(request, 'cadastro.html', contexto_form)

        if User.objects.filter(email__iexact=email_digitado).exists() or User.objects.filter(username__iexact=email_digitado).exists():
            messages.error(
                request,
                "Esse email já tem uma conta. Se deseja entrar, vá para a página de login."
            )
            return render(request, 'cadastro.html', contexto_form)

        try:
            with transaction.atomic():
                user = User.objects.create_user(
                    username=email_digitado,
                    email=email_digitado,
                    password=senha_digitada,
                    first_name=nome_digitado
                )

                Paciente.objects.create(
                    usuario=user,
                    cpf=cpf_digitado
                )
        except IntegrityError:
            messages.error(
                request,
                "Este CPF ou e-mail já está cadastrado. Se deseja entrar, vá para a página de login."
            )
            return render(request, 'cadastro.html', contexto_form)

        login(request, user)
        return redirect('home_privada')

    return render(request, 'cadastro.html')

@login_required(login_url='pagina_login')
def cadastro_enderecoP(request):
    if request.method == "POST":
        cep_digitado = request.POST.get('cep', '').replace('-', '').strip()

        if cep_digitado:
            url = f"https://viacep.com.br/ws/{cep_digitado}/json/"

            try:
                resposta = requests.get(url)

                if resposta.status_code == 200:
                    dados = resposta.json()

                    if "erro" not in dados:
                        try:
                            perfil = Paciente.objects.get(usuario=request.user)

                            perfil.cep = cep_digitado
                            perfil.rua = dados.get('logradouro')
                            perfil.bairro = dados.get('bairro')
                            perfil.cidade = dados.get('localidade')
                            perfil.uf = dados.get('uf')

                            perfil.save()
                            messages.success(request, "Endereço atualizado com sucesso!")
                            return redirect('perfil_usuario')

                        except Paciente.DoesNotExist:
                            messages.error(request, "Perfil de paciente não encontrado.")

                    else:
                        messages.error(request, "CEP não encontrado.")
            except requests.exceptions.RequestException:
                messages.error(request, "Erro ao consultar o ViaCEP. Tente novamente.")

    return render(request, 'pagina_usuario.html')


TIPOS_SANGUINEOS = ['AB+', 'AB-', 'A+', 'A-', 'B+', 'B-', 'O+', 'O-']


@login_required(login_url='pagina_login')
def perfil_view(request):
    paciente, _ = Paciente.objects.get_or_create(
        usuario=request.user,
        defaults={'cpf': ''}
    )
    planos_saude = PlanoSaude.objects.all()

    if request.method == "POST":
        acao = request.POST.get('acao', '')

        if acao == 'atualizar_prontuario':
            tipo_sang = request.POST.get('tipo_sanguineo', '').strip()
            doencas = request.POST.get('doencas_cronicas', '').strip()
            plano_id = request.POST.get('plano_de_saude')

            paciente.tipo_sanguineo = tipo_sang if tipo_sang in TIPOS_SANGUINEOS else None
            paciente.doencas_cronicas = doencas or None
            paciente.plano_de_saude = (
                PlanoSaude.objects.filter(id=plano_id).first() if plano_id else None
            )
            paciente.save()

            messages.success(request, "Dados do prontuário atualizados com sucesso!")
            return redirect('perfil_usuario')

        cep_digitado = request.POST.get('cep', '').replace('-', '').strip()
        rua_digitada = request.POST.get('rua', '').strip()
        bairro_digitada = request.POST.get('bairro', '').strip()
        cidade_digitada = request.POST.get('cidade', '').strip()
        uf_digitada = request.POST.get('uf', '').strip().upper()

        paciente.cep = cep_digitado
        paciente.rua = rua_digitada
        paciente.bairro = bairro_digitada
        paciente.cidade = cidade_digitada
        paciente.uf = uf_digitada
        paciente.save()

        messages.success(request, "Endereço atualizado com sucesso!")
        return redirect('perfil_usuario')

    return render(request, 'pagina_usuario.html', {
        'paciente': paciente,
        'planos_saude': planos_saude,
        'tipos_sanguineos': TIPOS_SANGUINEOS,
    })


def logout_view(request):
    logout(request)
    return redirect('pagina_login')
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from hospital.models import Hospital, PlanoSaude, Exame, ExameEspecifico
from pacientes.models import Paciente
from geopy.geocoders import Nominatim
from geopy.distance import geodesic

@login_required(login_url='pagina_login')
def buscar_hospitais(request):
    cidade_escolhida = request.GET.get('cidade', '').strip()
    plano_id = request.GET.get('plano', '').strip()
    exame_id = request.GET.get('exame', '').strip()
    perto = request.GET.get('perto_de_mim') == 'on'

    hospitais = Hospital.objects.all()

    if cidade_escolhida:
        hospitais = hospitais.filter(cidade__icontains=cidade_escolhida)

    if plano_id:
        hospitais = hospitais.filter(planos_aceitos__id=plano_id)

    if exame_id:
        hospitais = hospitais.filter(exames_disponiveis__id=exame_id)

    hospitais = hospitais.distinct()

    paciente = Paciente.objects.filter(usuario=request.user).first()
    ponto_paciente = None

    if paciente and (paciente.rua or paciente.cep or paciente.cidade):
        try:
            geolocator = Nominatim(user_agent="app_saude_baixada_santista", timeout=5)
            if paciente.rua:
                endereco_busca = f"{paciente.rua}, {paciente.cidade or 'Santos'}, SP, Brasil"
            elif paciente.cep:
                endereco_busca = f"{paciente.cep}, Brasil"
            else:
                endereco_busca = f"{paciente.cidade}, SP, Brasil"

            local_paciente = geolocator.geocode(endereco_busca)
            if local_paciente:
                ponto_paciente = (local_paciente.latitude, local_paciente.longitude)
        except Exception:
            ponto_paciente = None

    ordem = []
    for hospital in hospitais:
        distancia_km = None
        if ponto_paciente and hospital.latitude is not None and hospital.longitude is not None:
            ponto_hospital = (hospital.latitude, hospital.longitude)
            distancia_km = round(geodesic(ponto_paciente, ponto_hospital).km, 1)

        ordem.append({
            'hospital': hospital,
            'distancia_km': distancia_km
        })

    if perto:
        ordem.sort(key=lambda item: (item['distancia_km'] is None, item['distancia_km']))

    context = {
        'hospitais_distante': ordem,
        'planos': PlanoSaude.objects.all(),
        'exames': ExameEspecifico.objects.all(),
        'municipios_baixada': ['Santos', 'São Vicente', 'Praia Grande', 'Cubatão', 'Guarujá', 'Itanhaém', 'Bertioga', 'Mongaguá', 'Peruíbe']
    }

    return render(request, 'busca.html', context)
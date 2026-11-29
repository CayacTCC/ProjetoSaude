from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from geopy.geocoders import Nominatim
from geopy.distance import geodesic
from .models import Hospital
from pacientes.models import Paciente


@login_required(login_url='pagina_login')
def listar_hospitais_perto(request):
    paciente = Paciente.objects.get(usuario=request.user)

    geolocator = Nominatim(user_agent="app_saude_baixada_santista")
    endereco_busca = f"{paciente.rua or ''}, {paciente.cidade or 'Santos'}, SP, Brasil"
    local_paciente = geolocator.geocode(endereco_busca)
    hospitais = Hospital.objects.all()
    lista_ordenada = []

    if local_paciente:
        ponto_paciente = (local_paciente.latitude, local_paciente.longitude)

        for hospital in hospitais:
            if hospital.latitude and hospital.longitude:
                ponto_hospital = (hospital.latitude, hospital.longitude)
                distancia = geodesic(ponto_paciente, ponto_hospital).km

                lista_ordenada.append({
                    'hospital': hospital,
                    'distancia_km': round(distancia, 1)
                })

        lista_ordenada.sort(key=lambda item: item['distancia_km'])

    return render(request, 'arquivo_fantasma.html', {
        'hospitais_com_distancia': lista_ordenada,
        'paciente': paciente
    })


@login_required(login_url='pagina_login')
def detalhe_hospital(request, pk):
    hospital = get_object_or_404(Hospital, pk=pk)
    
    # Organiza os exames disponíveis do hospital agrupados por Tipo de Exame
    exames_por_tipo = {}
    for exame_esp in hospital.exames_disponiveis.all():
        tipo_nome = exame_esp.exame_base.tipo.nome
        if tipo_nome not in exames_por_tipo:
            exames_por_tipo[tipo_nome] = []
        exames_por_tipo[tipo_nome].append(exame_esp)

    context = {
        'hospital': hospital,
        'exames_por_tipo': exames_por_tipo,
    }
    return render(request, 'detalhe_hospital.html', context)
from datetime import datetime, date, time
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from .models import Agendamento, Medico, HorarioMedico
from pacientes.models import Paciente
from hospital.models import Hospital, ExameEspecifico, PlanoSaude


@login_required(login_url='pagina_login')
def criar_agendamento(request, hospital_id=None):
    paciente = get_object_or_404(Paciente, usuario=request.user)
    hospitais = Hospital.objects.all()
    exames = ExameEspecifico.objects.all()
    planos = PlanoSaude.objects.all().order_by('nome')
    hoje = timezone.localdate()

    cidades = (
        Hospital.objects.exclude(cidade__isnull=True)
        .exclude(cidade__exact='')
        .values_list('cidade', flat=True)
        .distinct()
        .order_by('cidade')
    )

    hospital_fixo = None
    if hospital_id is not None:
        hospital_fixo = get_object_or_404(Hospital, id=hospital_id)

    contexto_base = {
        'hospital': hospital_fixo,
        'hospitais': hospitais,
        'exames': exames,
        'planos': planos,
        'cidades': cidades,
        'paciente': paciente,
        'data_minima': hoje.isoformat(),
    }

    if request.method == "POST":
        id_escolhido = hospital_id or request.POST.get('hospital_id')
        if not id_escolhido:
            messages.error(request, "Selecione um hospital antes de confirmar o agendamento.")
            return render(request, 'agendamento.html', contexto_base)

        hospital = get_object_or_404(Hospital, id=id_escolhido)

        medico_id = request.POST.get('medico_id')
        exame_id = request.POST.get('exame_id')
        data_str = request.POST.get('data')
        horario_str = request.POST.get('horario')
        obs = request.POST.get('observacoes')

        if not data_str or not horario_str:
            messages.error(request, "Escolha uma data e um horário disponível.")
            return render(request, 'agendamento.html', contexto_base)

        try:
            data_consulta = date.fromisoformat(data_str)
            horario_consulta = datetime.strptime(horario_str, "%H:%M").time()
        except ValueError:
            messages.error(request, "Data ou horário inválido.")
            return render(request, 'agendamento.html', contexto_base)

        if data_consulta < hoje:
            messages.error(request, "Não é possível agendar consultas ou exames em datas anteriores a hoje.")
            return render(request, 'agendamento.html', contexto_base)

        medico = Medico.objects.filter(id=medico_id, hospital=hospital).first() if medico_id else None
        exame = ExameEspecifico.objects.filter(id=exame_id).first() if exame_id else None

        Agendamento.objects.create(
            paciente=paciente,
            hospital=hospital,
            medico=medico,
            exame_especifico=exame,
            data_consulta=data_consulta,
            horario_consulta=horario_consulta,
            observacoes=obs
        )
        messages.success(request, "Consulta agendada com sucesso!")
        return redirect('minhas_consultas')

    return render(request, 'agendamento.html', contexto_base)


@login_required(login_url='pagina_login')
def api_hospitais_por_cidade(request):
    cidade = request.GET.get('cidade', '').strip()
    tipo = request.GET.get('tipo_atendimento', '').strip().upper()
    paciente = get_object_or_404(Paciente, usuario=request.user)

    if not cidade:
        return JsonResponse({'hospitais': []})

    hospitais = Hospital.objects.filter(cidade__iexact=cidade)

    if tipo == 'PLANO':
        if paciente.plano_de_saude:
            hospitais = hospitais.filter(planos_aceitos=paciente.plano_de_saude)
        else:
            hospitais = Hospital.objects.none()

    elif tipo == 'SUS':
        hospitais = hospitais.filter(planos_aceitos__nome__icontains='SUS')

    elif tipo == 'PARTICULAR':
        if PlanoSaude.objects.filter(nome__icontains='particular').exists():
            hospitais = hospitais.filter(planos_aceitos__nome__icontains='particular')
        else:
            hospitais = hospitais.filter(planos_aceitos__isnull=False).exclude(
                planos_aceitos__nome__icontains='SUS'
            )

    hospitais = hospitais.order_by('nome').distinct()

    return JsonResponse({
        'hospitais': [{'id': h.id, 'nome': h.nome} for h in hospitais]
    })


@login_required(login_url='pagina_login')
def api_exames_por_hospital(request, hospital_id):
    hospital = get_object_or_404(Hospital, id=hospital_id)
    exames = hospital.exames_disponiveis.select_related('exame_base__tipo').all().order_by('nome')

    return JsonResponse({
        'exames': [
            {
                'id': e.id,
                'nome': e.nome,
                'descricao': e.descricao or '',
                'area_id': e.exame_base.tipo_id if e.exame_base else None,
            }
            for e in exames
        ]
    })


@login_required(login_url='pagina_login')
def api_medicos_por_hospital(request, hospital_id):
    hospital = get_object_or_404(Hospital, id=hospital_id)
    exame_id = request.GET.get('exame_id', '').strip()

    medicos = Medico.objects.filter(hospital=hospital).order_by('nome')
    if exame_id.isdigit():
        medicos = medicos.filter(exames_realizados__id=int(exame_id))

    medicos = medicos.distinct()

    return JsonResponse({
        'medicos': [
            {
                'id': m.id,
                'nome': m.nome,
                'area': m.get_area_display(),
            }
            for m in medicos
        ]
    })


@login_required(login_url='pagina_login')
def api_horarios_disponiveis(request):
    hospital_id = request.GET.get('hospital_id', '').strip()
    medico_id = request.GET.get('medico_id', '').strip()
    data_str = request.GET.get('data', '').strip()
    hoje = timezone.localdate()

    if not hospital_id or not data_str:
        return JsonResponse({'horarios': []})

    try:
        data_consulta = date.fromisoformat(data_str)
    except ValueError:
        return JsonResponse({'horarios': []})

    if data_consulta < hoje:
        return JsonResponse({'horarios': [], 'erro': 'Data anterior a hoje.'})

    dia_semana = data_consulta.weekday()

    if medico_id.isdigit():
        horarios_qs = HorarioMedico.objects.filter(
            medico_id=int(medico_id),
            medico__hospital_id=int(hospital_id),
            dia_semana=dia_semana
        ).values_list('horario', flat=True).distinct().order_by('horario')
    else:
        horarios_qs = HorarioMedico.objects.filter(
            medico__hospital_id=int(hospital_id),
            dia_semana=dia_semana
        ).values_list('horario', flat=True).distinct().order_by('horario')

    horarios_base = list(horarios_qs)

    if not horarios_base:
        horarios_base = [
            time(8, 0), time(9, 0), time(10, 0), time(11, 0),
            time(14, 0), time(15, 0), time(16, 0)
        ]

    ocupados = set(
        Agendamento.objects.filter(
            hospital_id=int(hospital_id),
            data_consulta=data_consulta,
            status='AGENDADO'
        ).values_list('horario_consulta', flat=True)
    )

    livres = [
        h.strftime('%H:%M')
        for h in horarios_base
        if h not in ocupados
    ]

    return JsonResponse({'horarios': livres})


@login_required(login_url='pagina_login')
def minhas_consultas(request):
    paciente = get_object_or_404(Paciente, usuario=request.user)
    consultas = Agendamento.objects.filter(paciente=paciente).select_related(
        'hospital', 'medico', 'exame_especifico'
    ).order_by('-data_consulta', '-horario_consulta')

    return render(request, 'consultas.html', {
        'consultas': consultas,
        'paciente': paciente,
        'url_inicio': 'home_privada',
        'url_perfil': 'perfil_usuario',
    })


@login_required(login_url='pagina_login')
def cancelar_agendamento(request, agendamento_id):
    paciente = get_object_or_404(Paciente, usuario=request.user)
    agendamento = get_object_or_404(Agendamento, id=agendamento_id, paciente=paciente)

    if request.method == "POST":
        agendamento.status = 'CANCELADO'
        agendamento.save()
        messages.success(request, "Agendamento cancelado com sucesso!")

    return redirect('minhas_consultas')
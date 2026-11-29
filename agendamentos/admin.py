from django.contrib import admin
from .models import Agendamento, Medico, HorarioMedico


class HorarioMedicoInline(admin.TabularInline):
    model = HorarioMedico
    extra = 1


@admin.register(Medico)
class MedicoAdmin(admin.ModelAdmin):
    list_display = ('nome', 'area', 'hospital', 'crm')
    list_filter = ('hospital', 'area')
    search_fields = ('nome', 'crm', 'hospital__nome')
    filter_horizontal = ('exames_realizados',)
    inlines = [HorarioMedicoInline]

    def formfield_for_manytomany(self, db_field, request, **kwargs):
        if db_field.name == 'exames_realizados':
            object_id = request.resolver_match.kwargs.get('object_id')
            if object_id:
                medico_obj = self.get_object(request, object_id)
                if medico_obj and medico_obj.hospital_id:
                    kwargs['queryset'] = medico_obj.hospital.exames_disponiveis.order_by('nome')
            else:
                from hospital.models import ExameEspecifico
                kwargs['queryset'] = ExameEspecifico.objects.all().order_by('nome')
                
        return super().formfield_for_manytomany(db_field, request, **kwargs)

@admin.register(HorarioMedico)
class HorarioMedicoAdmin(admin.ModelAdmin):
    list_display = ('medico', 'dia_semana', 'horario')
    list_filter = ('dia_semana', 'medico__hospital', 'medico__area')


@admin.register(Agendamento)
class AgendamentoAdmin(admin.ModelAdmin):
    list_display = ('paciente', 'hospital', 'medico', 'data_consulta', 'horario_consulta', 'status')
    list_filter = ('status', 'data_consulta', 'hospital')
    search_fields = ('paciente__usuario__first_name', 'paciente__cpf', 'hospital__nome', 'medico__nome')
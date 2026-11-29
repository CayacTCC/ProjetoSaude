from django.db import models
from django.core.exceptions import ValidationError
from pacientes.models import Paciente
from hospital.models import Hospital, ExameEspecifico


AREAS_MEDICAS = [
    ('CARDIOLOGISTA', 'Cardiologista'),
    ('GASTROENTEROLOGISTA', 'Gastroenterologista'),
    ('COLOPROCTOLOGISTA', 'Coloproctologista (Proctologista)'),
    ('PNEUMOLOGISTA', 'Pneumologista'),
    ('NEUROLOGISTA', 'Neurologista'),
    ('NEUROFISIOLOGISTA_CLINICO', 'Neurofisiologista clínico'),
    ('GINECOLOGISTA', 'Ginecologista'),
    ('OBSTETRA', 'Obstetra'),
    ('OTORRINOLARINGOLOGISTA', 'Otorrinolaringologista'),
    ('OFTALMOLOGISTA', 'Oftalmologista'),
    ('UROLOGISTA', 'Urologista'),
    ('ANGIOLOGISTA', 'Angiologista'),
    ('CIRURGIAO_VASCULAR', 'Cirurgião vascular'),
    ('RADIOLOGISTA', 'Radiologista'),
    ('PATOLOGISTA', 'Patologista'),
    ('PATOLOGISTA_CLINICO', 'Patologista clínico'),
]


class Medico(models.Model):
    nome = models.CharField(max_length=150)
    crm = models.CharField(max_length=30, blank=True, null=True)
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, related_name='medicos')
    area = models.CharField(
        max_length=40,
        choices=AREAS_MEDICAS,
        verbose_name="Área Médica"
    )
    exames_realizados = models.ManyToManyField(
        ExameEspecifico,
        blank=True,
        related_name='medicos',
        verbose_name="Exames que realiza"
    )

    class Meta:
        ordering = ['nome']
        verbose_name = "Médico"
        verbose_name_plural = "Médicos"

    def clean(self):
        super().clean()
        
        if self.hospital_id and self.area:
            qs = Medico.objects.filter(hospital=self.hospital, area=self.area)
            if self.pk:
                qs = qs.exclude(pk=self.pk)
            if qs.count() >= 3:
                raise ValidationError(
                    f"Este hospital já possui o limite de 3 médicos cadastrados na área '{self.get_area_display()}'."
                )

        if self.pk and self.hospital_id:
            exames_medico = self.exames_realizados.all()
            exames_hospital = self.hospital.exames_disponiveis.all()
            
            
            for exame in exames_medico:
                if exame not in exames_hospital:
                    raise ValidationError(
                        f"O exame '{exame.nome}' não é realizado/disponibilizado pelo hospital {self.hospital.nome}."
                    )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.nome} - {self.get_area_display()} ({self.hospital.nome})"


class HorarioMedico(models.Model):
    DIAS_SEMANA = [
        (0, 'Segunda-feira'),
        (1, 'Terça-feira'),
        (2, 'Quarta-feira'),
        (3, 'Quinta-feira'),
        (4, 'Sexta-feira'),
        (5, 'Sábado'),
        (6, 'Domingo'),
    ]

    medico = models.ForeignKey(Medico, on_delete=models.CASCADE, related_name='horarios')
    dia_semana = models.IntegerField(choices=DIAS_SEMANA)
    horario = models.TimeField()

    class Meta:
        ordering = ['dia_semana', 'horario']
        unique_together = ('medico', 'dia_semana', 'horario')
        verbose_name = "Horário do Médico"
        verbose_name_plural = "Horários dos Médicos"

    def __str__(self):
        return f"{self.medico.nome} - {self.get_dia_semana_display()} às {self.horario.strftime('%H:%M')}"


class Agendamento(models.Model):
    STATUS_CHOICES = [
        ('AGENDADO', 'Agendado'),
        ('REALIZADO', 'Realizado'),
        ('CANCELADO', 'Cancelado'),
    ]

    paciente = models.ForeignKey(Paciente, on_delete=models.CASCADE, related_name='agendamentos')
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, related_name='agendamentos')
    medico = models.ForeignKey(
        Medico,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='agendamentos'
    )
    exame_especifico = models.ForeignKey(ExameEspecifico, on_delete=models.SET_NULL, null=True, blank=True)

    data_consulta = models.DateField()
    horario_consulta = models.TimeField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='AGENDADO')
    observacoes = models.TextField(blank=True, null=True)
    data_criacao = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        nome_paciente = self.paciente.usuario.first_name if self.paciente.usuario else self.paciente.cpf
        return f"{nome_paciente} - {self.hospital.nome} ({self.data_consulta})"

    class Meta:
        ordering = ['-data_consulta', '-horario_consulta']
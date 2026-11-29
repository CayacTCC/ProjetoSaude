document.addEventListener('DOMContentLoaded', function () {
    var selectTipo = document.getElementById('tipo_atendimento');
    var selectCidade = document.getElementById('cidade_select');
    var campoHospital = document.getElementById('hospital_id');
    var selectExame = document.getElementById('exame_id');
    var selectMedico = document.getElementById('medico_id');
    var inputData = document.getElementById('data');
    var selectHorario = document.getElementById('horario');

    var boxDescricao = document.getElementById('exame-descricao-box');
    var tituloDescricao = document.getElementById('exame-descricao-titulo');
    var textoDescricao = document.getElementById('exame-descricao-texto');

    if (!campoHospital || !selectExame) return;

    var urlHospitais = campoHospital.dataset.urlHospitais;
    var urlExamesTemplate = campoHospital.dataset.urlExamesBase;
    var urlMedicosTemplate = campoHospital.dataset.urlMedicosBase;
    var urlHorarios = campoHospital.dataset.urlHorarios;

    function parseDataLocal(isoStr) {
        if (!isoStr || typeof isoStr !== 'string') return null;
        var partes = isoStr.split('-');
        if (partes.length !== 3) return null;
        var anoStr = partes[0];
        var ano = parseInt(anoStr, 10);
        var mes = parseInt(partes[1], 10) - 1;
        var dia = parseInt(partes[2], 10);
        if (isNaN(ano) || isNaN(mes) || isNaN(dia)) return null;
        return {
            date: new Date(ano, mes, dia, 0, 0, 0, 0),
            anoCompleto: anoStr.length === 4 && ano >= 1000
        };
    }

    function getHojeDataLocal() {
        var agora = new Date();
        return new Date(agora.getFullYear(), agora.getMonth(), agora.getDate(), 0, 0, 0, 0);
    }

    function formatarIsoLocal(dataObj) {
        var ano = dataObj.getFullYear();
        var mes = String(dataObj.getMonth() + 1).padStart(2, '0');
        var dia = String(dataObj.getDate()).padStart(2, '0');
        return ano + '-' + mes + '-' + dia;
    }

    var hojeData = getHojeDataLocal();
    if (inputData && !inputData.min) {
        inputData.min = formatarIsoLocal(hojeData);
    }

    function resetarHorarios(textoPadrao) {
        if (!selectHorario) return;
        selectHorario.innerHTML = '<option value="">' + (textoPadrao || 'Selecione a data primeiro...') + '</option>';
        selectHorario.disabled = true;
    }

    function resetarMedicos(textoPadrao) {
        if (!selectMedico) return;
        selectMedico.innerHTML = '<option value="">' + (textoPadrao || 'Selecione o exame primeiro...') + '</option>';
        selectMedico.disabled = true;
        resetarHorarios('Selecione a data primeiro...');
    }

    function atualizarDescricaoExame() {
        if (!boxDescricao || !tituloDescricao || !textoDescricao) return;

        var opcaoSelecionada = selectExame.options[selectExame.selectedIndex];
        var descricao = opcaoSelecionada && opcaoSelecionada.dataset.descricao
            ? opcaoSelecionada.dataset.descricao.trim()
            : '';

        if (opcaoSelecionada && opcaoSelecionada.value && descricao) {
            tituloDescricao.textContent = opcaoSelecionada.textContent;
            textoDescricao.textContent = descricao;
            boxDescricao.style.display = 'block';
        } else {
            tituloDescricao.textContent = '';
            textoDescricao.textContent = '';
            boxDescricao.style.display = 'none';
        }
    }

    function resetarExames(textoPadrao, habilitar) {
        if (textoPadrao === undefined) textoPadrao = 'Selecione o hospital primeiro...';
        if (habilitar === undefined) habilitar = false;

        selectExame.innerHTML = '<option value="">' + textoPadrao + '</option>';
        selectExame.disabled = !habilitar;
        atualizarDescricaoExame();
        resetarMedicos('Selecione o exame primeiro...');
    }

    function resetarHospitais(textoPadrao) {
        if (textoPadrao === undefined) textoPadrao = 'Selecione a cidade primeiro...';
        if (campoHospital.tagName !== 'SELECT') return;

        campoHospital.innerHTML = '<option value="">' + textoPadrao + '</option>';
        campoHospital.disabled = true;
        resetarExames('Selecione o hospital primeiro...', false);
    }

    function carregarMedicosPorExame(hospitalId, exameId) {
        if (!selectMedico || !urlMedicosTemplate || !hospitalId || !exameId) {
            resetarMedicos('Selecione o exame primeiro...');
            return;
        }

        resetarMedicos('Carregando médicos do exame...');
        var url = urlMedicosTemplate.replace('/0/', '/' + hospitalId + '/') +
            '?exame_id=' + encodeURIComponent(exameId);

        fetch(url)
            .then(function (res) {
                if (!res.ok) throw new Error('HTTP ' + res.status);
                return res.json();
            })
            .then(function (data) {
                if (data.medicos && data.medicos.length > 0) {
                    selectMedico.innerHTML = '<option value="">Selecione um médico...</option>';
                    data.medicos.forEach(function (med) {
                        var opt = document.createElement('option');
                        opt.value = med.id;
                        opt.textContent = med.nome + ' (' + med.area + ')';
                        selectMedico.appendChild(opt);
                    });
                    selectMedico.disabled = false;
                } else {
                    resetarMedicos('Nenhum médico deste hospital faz este exame');
                }

                if (inputData && inputData.value) {
                    carregarHorarios({ mostrarAlerta: false });
                }
            })
            .catch(function (err) {
                console.error('Erro ao buscar médicos:', err);
                resetarMedicos('Erro ao carregar médicos');
            });
    }

    function carregarHorarios(opcoes) {
        var mostrarAlerta = opcoes && opcoes.mostrarAlerta === true;

        if (!selectHorario || !urlHorarios || !inputData || !inputData.value) {
            resetarHorarios('Selecione a data primeiro...');
            return;
        }

        var infoData = parseDataLocal(inputData.value);
        if (!infoData) {
            resetarHorarios('Escolha uma data válida...');
            return;
        }

        // Ainda está digitando o ano (ex: 0002): espera terminar de digitar
        if (!infoData.anoCompleto) {
            resetarHorarios('Complete o ano da data...');
            return;
        }

        if (infoData.date < hojeData) {
            if (mostrarAlerta) {
                alert('Não é permitido escolher uma data anterior a hoje.');
                inputData.value = '';
            }
            resetarHorarios('Escolha uma data a partir de hoje...');
            return;
        }

        var hospitalId = campoHospital.value;
        if (!hospitalId) {
            resetarHorarios('Selecione o hospital primeiro...');
            return;
        }

        if (selectMedico && selectMedico.disabled) {
            resetarHorarios('Selecione um médico disponível primeiro...');
            return;
        }

        resetarHorarios('Carregando horários...');
        var params = new URLSearchParams({
            hospital_id: hospitalId,
            data: inputData.value
        });

        if (selectMedico && selectMedico.value) {
            params.append('medico_id', selectMedico.value);
        }

        fetch(urlHorarios + '?' + params.toString())
            .then(function (res) {
                if (!res.ok) throw new Error('HTTP ' + res.status);
                return res.json();
            })
            .then(function (data) {
                if (data.horarios && data.horarios.length > 0) {
                    selectHorario.innerHTML = '<option value="">Selecione um horário...</option>';
                    data.horarios.forEach(function (hora) {
                        var opt = document.createElement('option');
                        opt.value = hora;
                        opt.textContent = hora;
                        selectHorario.appendChild(opt);
                    });
                    selectHorario.disabled = false;
                } else {
                    resetarHorarios('Nenhum horário disponível nesta data');
                }
            })
            .catch(function (err) {
                console.error('Erro ao buscar horários:', err);
                resetarHorarios('Erro ao carregar horários');
            });
    }

    function carregarExames(hospitalId) {
        if (!hospitalId) {
            resetarExames('Selecione o hospital primeiro...', false);
            return;
        }

        if (!urlExamesTemplate) {
            resetarExames('Erro ao carregar exames', false);
            return;
        }

        resetarExames('Carregando exames...', false);
        var urlExames = urlExamesTemplate.replace('/0/', '/' + hospitalId + '/');

        fetch(urlExames)
            .then(function (res) {
                if (!res.ok) throw new Error('HTTP ' + res.status);
                return res.json();
            })
            .then(function (data) {
                if (data.exames && data.exames.length > 0) {
                    selectExame.innerHTML = '<option value="">Selecione um exame...</option>';
                    data.exames.forEach(function (exame) {
                        var opt = document.createElement('option');
                        opt.value = exame.id;
                        opt.textContent = exame.nome;
                        opt.dataset.descricao = exame.descricao || '';
                        selectExame.appendChild(opt);
                    });
                    selectExame.disabled = false;
                } else {
                    resetarExames('Nenhum exame cadastrado neste hospital', false);
                }
                atualizarDescricaoExame();
            })
            .catch(function (err) {
                console.error('Erro ao buscar exames:', err);
                resetarExames('Erro ao carregar exames', false);
            });
    }

    function carregarHospitais(cidade) {
        resetarExames('Selecione o hospital primeiro...', false);

        if (!cidade) {
            resetarHospitais('Selecione a cidade primeiro...');
            return;
        }

        if (!urlHospitais) {
            resetarHospitais('URL de hospitais não configurada');
            return;
        }

        var tipoAtendimento = selectTipo ? selectTipo.value : '';
        resetarHospitais('Carregando hospitais...');

        var params = new URLSearchParams({
            cidade: cidade,
            tipo_atendimento: tipoAtendimento
        });

        fetch(urlHospitais + '?' + params.toString())
            .then(function (res) {
                if (!res.ok) throw new Error('HTTP ' + res.status);
                return res.json();
            })
            .then(function (data) {
                campoHospital.innerHTML = '<option value="">Selecione um hospital...</option>';
                if (data.hospitais && data.hospitais.length > 0) {
                    data.hospitais.forEach(function (hosp) {
                        var opt = document.createElement('option');
                        opt.value = hosp.id;
                        opt.textContent = hosp.nome;
                        campoHospital.appendChild(opt);
                    });
                    campoHospital.disabled = false;
                } else {
                    resetarHospitais('Nenhum hospital disponível para esse filtro');
                }
            })
            .catch(function (err) {
                console.error('Erro ao buscar hospitais:', err);
                resetarHospitais('Erro ao carregar hospitais');
            });
    }

    if (selectTipo) {
        selectTipo.addEventListener('change', function () {
            if (selectCidade && selectCidade.value) {
                carregarHospitais(selectCidade.value);
            } else {
                resetarHospitais('Selecione a cidade primeiro...');
            }
        });
    }

    if (selectCidade) {
        selectCidade.addEventListener('change', function (e) {
            carregarHospitais(e.target.value);
        });
    }

    if (campoHospital.tagName === 'SELECT') {
        campoHospital.addEventListener('change', function (e) {
            carregarExames(e.target.value);
        });
    } else if (campoHospital.value) {
        carregarExames(campoHospital.value);
    }

    selectExame.addEventListener('change', function () {
        atualizarDescricaoExame();
        if (campoHospital.value && selectExame.value) {
            carregarMedicosPorExame(campoHospital.value, selectExame.value);
        } else {
            resetarMedicos('Selecione o exame primeiro...');
        }
    });

    if (selectMedico) {
        selectMedico.addEventListener('change', function () {
            carregarHorarios({ mostrarAlerta: true });
        });
    }

    if (inputData) {
        inputData.addEventListener('change', function () {
            carregarHorarios({ mostrarAlerta: false });
        });
        inputData.addEventListener('blur', function () {
            carregarHorarios({ mostrarAlerta: true });
        });
    }
});
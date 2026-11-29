document.addEventListener('DOMContentLoaded', () => {
    const dropdowns = document.querySelectorAll('.dropdown');

    dropdowns.forEach(dropdown => {
        const link = dropdown.querySelector('a');
        if (link) {
            link.addEventListener('click', (e) => {
                if (window.innerWidth <= 850) {
                    e.preventDefault();
                    dropdown.classList.toggle('open');
                }
            });
        }
    });

    // Troca de abas do painel
    const linksSecao = document.querySelectorAll('[data-secao]');
    const secoesPainel = document.querySelectorAll('.secao-painel');
    const linksSidebar = document.querySelectorAll('.sidebar-menu a');

    function ativarSecao(nomeSecao) {
        secoesPainel.forEach(secao => {
            secao.classList.toggle('ativa', secao.id === 'sec-' + nomeSecao);
        });

        linksSidebar.forEach(link => {
            link.classList.toggle('active', link.dataset.secao === nomeSecao);
        });
    }

    linksSecao.forEach(link => {
        link.addEventListener('click', (e) => {
            const secaoAlvo = link.dataset.secao;
            if (secaoAlvo) {
                e.preventDefault();
                ativarSecao(secaoAlvo);
            }
        });
    });

    // Auto-preenchimento de endereço via CEP (ViaCEP)
    const inputCep = document.getElementById('cep');
    const inputRua = document.getElementById('rua');
    const inputBairro = document.getElementById('bairro');
    const inputCidade = document.getElementById('cidade');
    const inputUf = document.getElementById('uf');

    const camposEndereco = [inputRua, inputBairro, inputCidade, inputUf].filter(Boolean);

    function setCarregandoEndereco(carregando) {
        camposEndereco.forEach(campo => {
            campo.classList.toggle('campo-loading', carregando);
        });
    }

    function limparCamposEndereco() {
        if (inputRua) inputRua.value = '';
        if (inputBairro) inputBairro.value = '';
        if (inputCidade) inputCidade.value = '';
        if (inputUf) inputUf.value = '';
    }

    // 1. Digita o CEP -> preenche Rua, Bairro, Cidade e UF
    if (inputCep) {
        inputCep.addEventListener('blur', async function () {
            const cep = inputCep.value.replace(/\D/g, '');
            inputCep.value = cep;

            if (!cep) return;

            if (cep.length !== 8) {
                alert('Digite um CEP válido com 8 números.');
                limparCamposEndereco();
                return;
            }

            setCarregandoEndereco(true);
            try {
                const response = await fetch(`https://viacep.com.br/ws/${cep}/json/`);
                const data = await response.json();

                if (!data.erro) {
                    if (inputRua) inputRua.value = data.logradouro || '';
                    if (inputBairro) inputBairro.value = data.bairro || '';
                    if (inputCidade) inputCidade.value = data.localidade || '';
                    if (inputUf) inputUf.value = (data.uf || '').toUpperCase();
                } else {
                    alert('CEP não encontrado.');
                    limparCamposEndereco();
                }
            } catch (error) {
                console.error('Erro ao buscar o CEP:', error);
                alert('Não foi possível consultar o CEP agora.');
            } finally {
                setCarregandoEndereco(false);
            }
        });
    }

    // 2. Preenche Rua, Cidade e UF (e opcionalmente Bairro) -> busca e preenche o CEP
    async function buscarCepPorEndereco() {
        const rua = inputRua ? inputRua.value.trim() : '';
        const bairro = inputBairro ? inputBairro.value.trim() : '';
        const cidade = inputCidade ? inputCidade.value.trim() : '';
        const uf = inputUf ? inputUf.value.trim().toUpperCase() : '';

        if (inputUf && uf) {
            inputUf.value = uf;
        }

        // ViaCEP exige UF (2 letras), Cidade e Rua (pelo menos 3 caracteres)
        if (!rua || rua.length < 3 || !cidade || cidade.length < 3 || uf.length !== 2) {
            return;
        }

        setCarregandoEndereco(true);
        try {
            const url = `https://viacep.com.br/ws/${encodeURIComponent(uf)}/${encodeURIComponent(cidade)}/${encodeURIComponent(rua)}/json/`;
            const response = await fetch(url);
            const resultados = await response.json();

            if (!Array.isArray(resultados) || resultados.length === 0) {
                return;
            }

            let match = resultados[0];
            if (bairro) {
                const bairroNormalizado = bairro.toLowerCase();
                match = resultados.find(item =>
                    (item.bairro || '').toLowerCase().includes(bairroNormalizado)
                ) || resultados[0];
            }

            if (match && match.cep && inputCep) {
                inputCep.value = match.cep.replace(/\D/g, '');
                if (inputBairro && !bairro && match.bairro) {
                    inputBairro.value = match.bairro;
                }
            }
        } catch (error) {
            console.error('Erro ao buscar CEP por endereço:', error);
        } finally {
            setCarregandoEndereco(false);
        }
    }

    camposEndereco.forEach(campo => {
        campo.addEventListener('blur', buscarCepPorEndereco);
    });
});
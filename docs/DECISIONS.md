# Decisões de projeto

Registro do **porquê** de cada escolha técnica. O código mostra o que faz; este arquivo guarda o raciocínio, o que foi medido e o que ficou de fora.

A Steam não documenta os endpoints usados aqui. Qualquer valor abaixo pode mudar sem aviso, por isso as medições levam data. Itens marcados como **Hipótese** ou **Pendente** ainda não foram confirmados.

---

## 1. HTTP + BeautifulSoup
- Status: aceita
- Verificado em: 2026-12-18

**Contexto.** Durante testes com bots anteriores, não era possível acessar o HTML da página web que estava sendo analisada diretamente, já que ele era montado de forma dinâmica por meio de JavaScript que era preenchido com as informações dos produtos, sendo necessário utilizar o Selenium com o Chrome Driver para simular o navegador e acessar a página para carregar as promoções. Isso trouxe custos concretos: `sleep` fixo para esperar o carregamento, processos do Chrome órfãos quando algo falhava antes do `quit()`, dependência da versão do driver e necessidade de instalar um navegador na hospedagem.

**Decisão.** Diferentemente da situação descrita, a listagem de promoções da Steam é retornada por meio de um JSON com a chave `results_html`, contendo o HTML já renderizado. Assim, a coleta das promoções utiliza `requests` + BeautifulSoup, uma vez que todos os dados necessários (desconto, preço final, ID do jogo) estão presentes nesse HTML, em atributos `data-*`, então não há JavaScript a executar.

**Alternativas Consideradas.**
- Selenium: descartado para a Steam, pelos custos descritos no contexto (lentidão, processos órfãos, driver e navegador na hospedagem). Continua sendo a escolha certa para sites que só montam o conteúdo via JavaScript (como o Terabyte), e pode entrar como outra implementação da mesma interface `Fonte`.
- API oficial (Web API com chave): não expõe uma lista de produtos em desconto.

**Consequências.**
- O parser é uma função pura (`html -> ofertas`) e pode ser testado offline com respostas salvas em `tests/fixtures/`, sem rede.
- O HTML é um formato não documentado: o parser conta os cartões que não consegue interpretar, e esse número funciona como alarme de mudança de layout.
- Hospedagem mais simples, sem navegador e sem requisito alto de memória.

---

## 2. Endpoint de listagem em vez de consultar cada jogo
- Status: aceita
- Verificado em: 2026-12-18

**Contexto.** O bot precisa descobrir quais jogos estão em promoção. A Store API tem um endpoint de detalhes por jogo (`appdetails`), mas verificar o catálogo inteiro um a um é inviável pelo número de requisições necessárias.

**Decisão.** Usar a listagem paginada da busca da loja (`/search/results/`), filtrada por promoções, que devolve até 50 cartões por requisição. Cada cartão traz o ID do jogo (`data-ds-appid`), o nome, o percentual de desconto (`data-discount`), o preço final em centavos (`data-price-final`) e o preço original em texto (`R$299,90`).

**Alternativas Consideradas.**
- `appdetails` por jogo: descartado para varrer a loja. Relatos de terceiros citam algo como 200 requisições a cada 5 minutos por IP, com resposta 429 acima disso. Serve para acompanhar uma lista curta de jogos (por exemplo, os que um usuário quer vigiar), não para varredura de diversas promoções.

**Consequências.**
- Uma varredura completa custa dezenas ou centenas de requisições, por isso há limite de páginas e pausa entre requisições (ver decisão 3).
- O cartão não tem data de término da promoção, então o campo é opcional no modelo (`termina_em: datetime | None`).
- O preço original só existe como texto. Ele é convertido para centavos e validado contra o desconto: `final ≈ original × (1 − desconto)`, com tolerância de 1 centavo. Divergência maior é registrada como aviso.
- Pendente: o limite de requisições do endpoint de listagem não foi medido. A pausa entre páginas é conservadora até que isso seja verificado.

---

## 3. Filtros de busca escolhidos
- Status: em verificação
- Medido em: 2026-12-18

**Contexto.** Sem filtros, a busca devolve o catálogo inteiro, incluindo DLCs, trilhas sonoras e softwares. Baixar e analisar tudo isso a cada ciclo seria caro e geraria notificações irrelevantes.

**Decisão.** Foi decidido reduzir o conjunto na origem, com parâmetros da própria busca, antes de aplicar filtros locais de notificação.

| Parâmetro | Função | 
|---|---|---|
| `specials=1` | Apenas itens em promoção | 
| `category1=998` | Apenas jogos (exclui DLCs, softwares, etc.) | 
| `supportedlang=brazilian` | Filtra jogos com suporte ao português do Brasil. Não define o idioma do texto exibido. | 
| `hidef2p=1` | Provavelmente oculta jogos gratuitos | 
| `cc=br` e `l=brazilian` | Fixam região e idioma do texto, para não depender do IP de quem hospeda o bot |
| `infinite=1` | Faz o endpoint responder com JSON (`results_html`) | 
| `sort_by` | Ordenação | 
| `snr`, `dynamic_data`, `hwtype` | Aparentam ser rastreamento ou estado de interface | 

**Alternativas Consideradas.**
- Varrer tudo e filtrar localmente: descartado, pois exigiria centenas de páginas por ciclo para descartar a maior parte dos itens.

**Consequências.**
- Mesmo filtrado, são milhares de itens. O recorte final combina três camadas: filtros na origem (acima), teto de páginas por varredura e filtros locais de notificação (desconto mínimo, preço máximo).
- O idioma é parâmetro de configuração, não valor fixo no código. Ativá-lo esconde promoções de jogos sem tradução, e quem usa o bot precisa saber disso.
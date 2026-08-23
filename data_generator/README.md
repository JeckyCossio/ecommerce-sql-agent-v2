# Gerador de dados

Esta pasta contém tudo o que é necessário para recriar o arquivo estático
`database/seed.sql`. O projeto principal não importa este pacote e continua
funcionando sem ele.

## Instalação

Na raiz do projeto, com o ambiente virtual ativado:

```powershell
pip install -r data_generator/requirements.txt
```

## Uso

Para recriar o seed padrão, com dados reproduzíveis:

```powershell
python -m data_generator.generate_data --seed 42
```

Outra semente produz outro conjunto de dados:

```powershell
python -m data_generator.generate_data --seed 123
```

O destino padrão é `database/seed.sql`. Use `--output caminho.sql` para gravar
em outro arquivo.

## Testes

Os quatro testes do gerador fazem parte da descoberta padrão do Pytest:

```powershell
pytest data_generator/tests
```

## Remoção

Apague somente a pasta `data_generator/`. O `database/seed.sql` já gerado
permanece pronto, e nenhuma dependência ou configuração do projeto principal
precisa ser alterada.

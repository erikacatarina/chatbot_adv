# ADR-0007: Modelo de acesso – vínculo com cliente/processo + perfil × sigilo

- Status: Aceito (a regra é aplicada na consulta de busca na Fase 4)
- Data: 2026-11-21

## Contexto

O requisito nº 1 diz que um usuário só recupera trechos de documentos que tem permissão de ver,
**por cliente/processo**. Além disso, cada documento tem um **nível de sigilo** e cada usuário tem
um **perfil**. É preciso uma regra única, simples de testar, que combine os três.

## Decisão

Um usuário **vê um documento** somente se as três condições forem verdadeiras:

1. **Perfil × sigilo:** a combinação (perfil do usuário, nível de sigilo do documento) existe na
   tabela `regras_sigilo`.

   | Perfil | interno | restrito | confidencial |
   |---|:-:|:-:|:-:|
   | sócio | ✔ | ✔ | ✔ |
   | advogado | ✔ | ✔ | ✔ |
   | estagiário | ✔ | ✘ | ✘ |

2. **Vínculo:** se o documento pertence a um cliente, o usuário precisa de uma permissão **ativa**
   (não revogada) naquele cliente **ou** naquele processo. Documentos sem cliente (modelos e notas
   gerais) dispensam vínculo.

3. **Vínculo reforçado para confidencial:** se o nível exige vínculo no processo
   (`niveis_sigilo.exige_vinculo_no_processo = true`, hoje só "confidencial") e o documento tem
   processo, a permissão tem de ser **no processo**. Permissão só no cliente não basta.

Também é exigido que o **usuário esteja ativo**.

**Sócio não é exceção:** sócios também precisam de vínculo. Isso respeita barreiras de
informação (*ethical walls*) em casos de conflito de interesses e evita um "superusuário" que, se
tiver a conta invadida, expõe tudo. **[VALIDAR com a sócia responsável]**

### Por que regras em tabela e não no código

As combinações perfil × sigilo ficam em tabelas preenchidas por migração. Assim, a regra é
**dado auditável e versionado**: mudar quem vê o quê exige uma migração revisada, e a aplicação
não tem permissão de alterar essas tabelas.

### Por que permissões são revogadas, não apagadas

Para a auditoria responder "quem tinha acesso a este processo em março?". A permissão ativa é a
que tem `revogada_em` nulo.

## Consequências

- (+) Três condições, todas em SQL, aplicadas na mesma consulta da busca (ADR-0001).
- (+) Cada condição tem teste próprio (Fase 4), incluindo o teste "estagiário nunca vê
  confidencial" e "pergunta citando o nome de outro cliente não vaza nada".
- (−) Para o advogado ver um documento confidencial do processo, alguém precisa cadastrá-lo na
  equipe do processo. Isso é intencional.
- **Ajuste nos dados fictícios:** a descrição do nível "interno" passa a ser "qualquer perfil, desde
  que tenha vínculo com o cliente/processo (ou documento sem cliente)".

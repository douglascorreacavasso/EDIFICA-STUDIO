# EDIFICA STUDIO — R0 visual/paramétrico

## Iniciar
Windows, Python 3.14 já disponível e PyQt6 instalado. Abra `Iniciar_EDIFICA.cmd` ou execute `python -B edifica_studio.py`. Nada é instalado automaticamente; sem servidor, Internet, hardware ou câmera. A primeira planta é sintética. Use Novo para começar vazia.

## Bancadas P14
1. **Planta 2D:** clique dois pontos com snap de 100 mm ou informe coordenadas; cotas visíveis em m, unidade de armazenamento mm. Portas/janelas têm ID de parede, deslocamento, largura, peitoril e altura; a cena 3D contém a abertura verdadeira.
2. **Níveis & mobiliário:** níveis com elevação e altura, catálogo esquemático, escada como bloco não normativo, materiais visuais, alterar/excluir elementos e desfazer. Não dimensiona escadas reais.
3. **Cortes & elevações:** corte pelo plano X com interseção das faces dos volumes, elevação frontal; alertas de restrição e sobreposição visual de mobiliário.
4. **Visualização 3D & export:** isometria por projeção, ajuste de luz visual; JSON editável, SVG da planta e OBJ visual. Não é motor de renderização física nem fatiador.

O ícone e a paleta vêm dos desenhos originais P14 do caderno. Interface PyQt6 desktop frameless arredondada, controles internos. Não requer CROMAVÉU em execução.

## Contratos e fronteira
- `Plan` (edifica.plan/1): unidade mm; levels, walls, openings, object_refs, constraints, revision. Abertura referencia explicitamente wall ID. IDs únicos.
- `Scene` (edifica.scene/1): mesh_refs, dimensions, unresolved; reconstrução determinística de prismas orientados e células recortadas.
- `Constraint`: id/kind/targets/tolerance; alinhamento horizontal, vertical, comprimento. Proposta de ajuste exige decisão explícita; incompatível/unknown não é preenchido silenciosamente.
- Quantitativo **geométrico visual** (comprimento de eixos e área de face descontando aberturas). Não desconta junções/encostos, não mede consumo real, cargas, fundações, quantidades de obra, segurança contra incêndio, acessibilidade normativa ou certificação estrutural.
- IFC 4.3 (buildingSMART IfcOpeningElement, IfcRelVoidsElement, IfcLocalPlacement) é referência conceitual de relação e identidade, **não** import/export IFC.

## Interoperabilidade
- **Mesa3D real:** `malha.js:lerOBJ` instalado importou 20/20 arquivos de fixture diretamente com módulo Three original. OBJ usa mm/Y-up: exporta (x,z,-y); o importador transforma (x,-z,y) de volta à geometria Z-up. Bounding box dentro de 0,02 mm, triângulos iguais. Nenhum firmware, impressão, perfil, hardware ou aplicativo existente alterado. OBJ é geometria para intercâmbio visual; células adjacentes e paredes em encontros podem ter faces coincidentes, não é malha de fabricação.
- **SCAN3D:** capacidade de reconstrução/render embutida em Mesa3D, metadados de proveniência examinados; não integrada nesta entrega. Fotos sem escala/calibração não podem gerar medidas confiáveis. Próxima versão deve importar referência autorizada com escala comprovada e alertas, não inferir medida.
- **MIMESIS, PRISMA/Minirender:** não encontramos integração nativa comprovada no ambiente/repositórios próprios consultados. Mantidos como pendências, não criamos motores substitutos.
- Não usar Arquiteto Infinity (identidade excluída).

## Testar
`python -B -m unittest -v test_edifica` — 15 testes, incluindo 20 plantas sintéticas com cotas, roundtrip e unknown.
`node --experimental-vm-modules test_native_mesa3d.cjs` — somente quando Mesa3D nativo estiver disponível; lê módulos em memória e prova 20 importações, sem abrir Mesa3D.
`python -B qa_offscreen.py` — renderização isolada das quatro telas + corte; valida navegação, mutação/undo em fixture. Capturas QA são sintéticas.
Anexos `exemplo-planta.json/.svg/.obj` servem para inspeção. Não há arquivo de obra real.
  
## Referências próprias pinadas
- Caderno Técnico R2, A06/P14: https://github.com/douglascorreacavasso/DOCUMENTA-O-BASE/blob/390ac399fd6d7137c62fef94447d9fe065d08431/projetos-em-planejamento/IDEIAS-NOVAS-CADERNO-TECNICO-R2.md (blob 285e37a5939162f670a5f66765f8c60412f4ea98).
- R3 conciliação: https://github.com/douglascorreacavasso/DOCUMENTA-O-BASE/blob/9f5425bb5ae7d9916cb1faac088dcd27ff6dc9e0/projetos-em-planejamento/IDEIAS-NOVAS-CONCILIACAO-R3.md
- https://github.com/douglascorreacavasso/Mesa3D e https://github.com/douglascorreacavasso/SCAN3D — capacidades examinadas, parser instalado pinado na evidência.
- [IfcOpeningElement](https://standards.buildingsmart.org/IFC/RELEASE/IFC4_3/HTML/lexical/IfcOpeningElement.htm), [IfcRelVoidsElement](https://standards.buildingsmart.org/IFC/RELEASE/IFC4_3/HTML/lexical/IfcRelVoidsElement.htm), [IfcLocalPlacement](https://standards.buildingsmart.org/IFC/RELEASE/IFC4_3/HTML/lexical/IfcLocalPlacement.htm).

R0 é candidato de desenvolvimento visual funcional. Antes de qualquer obra real, use profissional habilitado e ferramentas próprias de projeto executivo.

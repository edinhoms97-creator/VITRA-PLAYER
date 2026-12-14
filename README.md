# VITRA Player — projeto Android

Projeto Android para celular, TV, Box e Stick (Android 6.0/API 23 ou superior). A interface é carregada **do APK**, em `file:///android_asset/index.html`. O HTML da raiz e o asset são idênticos; o build verifica automaticamente essa integridade e falha se um deles estiver ausente, incompleto ou diferente.

## Requisitos

- Android Studio com Android SDK Platform **35** e Build Tools correspondentes.
- JDK **17** (o JDK incluído em versões recentes do Android Studio serve).
- Internet na primeira compilação para baixar Gradle 8.9, Android Gradle Plugin 8.7.3 e as dependências Media3 dos repositórios Google e Maven Central.
- Android System WebView atualizado no dispositivo. No TV/Box, o firmware precisa oferecer implementação compatível de WebView.

## Gerar APK de teste instalável

1. Abra esta pasta no Android Studio com **File → Open** e aguarde o Gradle Sync. Caso seja solicitado, instale a plataforma SDK 35.
2. Selecione **Build → Build APK(s)** na variante **debug**. O arquivo gerado é `app/build/outputs/apk/debug/app-debug.apk`, assinado automaticamente com a chave de debug. Builds de teste feitos em máquinas diferentes podem ter assinaturas diferentes: o Android poderá exigir desinstalar o app anterior, apagando os dados locais (faça backup das credenciais/listas antes).
3. Transfira o APK para o aparelho e instale-o; se necessário, permita instalação pela origem escolhida. Com ADB também é possível executar `adb install -r app/build/outputs/apk/debug/app-debug.apk`.

Pelo terminal, na raiz do projeto, o equivalente é:

```sh
# Linux/macOS
./gradlew assembleDebug
# Windows
# gradlew.bat assembleDebug
```

Para inspecionar a integridade antes e depois da compilação (Python 3 opcional):

```sh
python3 scripts/verify_project.py
python3 scripts/verify_project.py --apk app/build/outputs/apk/debug/app-debug.apk
```

A segunda verificação abre o APK e confere que `assets/index.html` é exatamente o HTML completo da raiz. Não é necessário disponibilizar um site externo para a interface.

## APK de release assinado

No Android Studio, use **Build → Generate Signed Bundle / APK → APK**. Escolha ou crie seu próprio keystore, mantenha-o em local seguro e selecione a variante **release**. O APK resultante é instalável após a assinatura. Não inclua o keystore, suas senhas nem `local.properties` no repositório. `./gradlew assembleRelease` sem configuração de assinatura produz um APK **não assinado**, não um APK final instalável.

## Operação

- O fundo cobre toda a janela, inclusive atrás das barras transparentes do sistema. Os painéis respeitam os recortes e usam o espaço horizontal extra sem esticar o texto nem cortar controles. A orientação do dispositivo é mantida; gire-o para ampliar a interface.
- Setas, OK/Enter e Voltar funcionam na WebView; no player nativo, os controles Media3 podem ser operados por D-pad. Toque e mouse também são aceitos. O botão Voltar fecha primeiro o player, a visualização de vídeo em tela cheia ou o modal aberto; a navegação restaura o foco e cancela carregamentos pendentes. O teclado usa `adjustPan`, sem recalcular a escala do painel durante a digitação.
- Configure Xtream pelo login. Em Configurações é possível abrir URLs ou arquivos M3U/XMLTV pelo seletor do sistema; nenhuma permissão de armazenamento é necessária. Os arquivos XMLTV/M3U locais precisam ser importados novamente para atualizar seus dados.
- Para reproduzir, o modo **Player Interno** usa Media3/ExoPlayer para HLS e MP4, além de outros formatos reconhecidos pela biblioteca. O botão Voltar retorna ao app; o modo **Player Externo** solicita a outro aplicativo instalado que abra a URL. A prévia pequena de canal no EPG continua usando a WebView do aparelho.
- O QR fornecido está incorporado, mas aponta para WhatsApp; não existe serviço de pareamento de login por trás dele neste projeto.

## Rede, formatos e privacidade

No APK, as requisições de texto Xtream, M3U e XMLTV usam uma ponte HTTP(S) nativa, portanto não dependem dos cabeçalhos CORS do servidor. A ponte aceita até 16 MiB por resposta, até cinco redirecionamentos HTTP(S), texto UTF-8 e não compartilha cookies de sessão da WebView. Há limite de tempo de 30 segundos, cancelamento ao navegar e mensagens para falhas de rede, TLS, HTTP, redirecionamento e tamanho. Listas grandes são exibidas em lotes para preservar a navegação. Ao abrir o mesmo HTML em um navegador comum, sem a ponte Android, `fetch` continua sujeito a CORS, conteúdo misto e regras do navegador.

São permitidos HTTP e HTTPS porque alguns fornecedores exigem HTTP. **HTTP não criptografa credenciais nem streams**; prefira HTTPS. As listas Xtream salvas guardam usuário e senha no armazenamento local da WebView, sem criptografia própria; o backup do aplicativo está desativado. O player externo recebe a URL completa do vídeo, que pode conter credenciais. Não use credenciais sensíveis em aparelhos compartilhados.

A ponte JavaScript é exposta somente à interface local empacotada; a WebView bloqueia navegação para páginas remotas, scripts remotos, quadros e acesso universal a arquivos. Alterações futuras no HTML devem preservar essas restrições. O carregamento de dados e a reprodução dependem também da disponibilidade/autorização do provedor, do formato de sua playlist e dos codecs do aparelho. Nenhum app consegue garantir todos os codecs ou streams em todos os dispositivos.

## Atualizar o HTML

Edite `index.html` na raiz e copie o arquivo inteiro para `app/src/main/assets/index.html` antes de compilar. Preserve a ponte `VitraAndroid` se quiser continuar usando rede e player nativos. O `verifyWebAssets` compara ambos automaticamente no `preBuild`; imagens em base64 continuam dentro do HTML e, portanto, do APK.

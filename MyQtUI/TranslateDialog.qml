/*
 * TranslateDialog.qml - 一键翻译对话框组件
 *
 * 文件说明：
 * 实现一键翻译功能的完整 UI 和逻辑，支持 OpenAI 兼容的 API 调用，
 * 实时显示翻译进度和统计信息。
 *
 * 主要功能：
 * 1. API 配置管理（地址、Token、模型名）
 * 2. 翻译提示词 (Prompt) 编辑
 * 3. 源语言选择
 * 4. 翻译进度实时显示
 * 5. 错误提示和处理
 *
 * 关键属性：
 * - tableModel: 从 Main.qml 传入的表格模型引用
 * - isTranslating: 当前是否正在翻译
 * - currentRecord/totalRecords: 翻译进度统计
 *
 * 与后端连接的信号：
 * - onTranslationStarted: 翻译开始
 * - onTranslationProgress: 进度更新
 * - onTranslationDataReady: 翻译数据准备就绪
 * - onTranslationCompleted: 翻译完成
 * - onRecordTranslated: 单条记录完成（用于进度显示）
 *
 * 作者: tyt
 */

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Dialog {
    id: translateDialog

    property int currentRecord: 0
    property bool isTranslating: false
    property var tableModel: null  // 从 Main.qml 传入

    property int totalRecords: 0

    // 从配置中加载设置
    function loadSettings() {
        apiUrlField.text = backend.load_config_api_url();
        apiTokenField.text = backend.load_config_api_token();
        modelField.text = backend.load_config_model_name();
        promptArea.text = backend.load_config_prompt();
    }

    // 保存设置到配置
    function saveSettings() {
        backend.save_config(
            apiUrlField.text,
            apiTokenField.text,
            modelField.text,
            promptArea.text
        );
    }
    function startTranslation() {
        // 验证输入
        if (apiTokenField.text.trim() === "") {
            errorLabel.text = "请输入API Token";
            errorLabel.visible = true;
            return;
        }

        if (apiUrlField.text.trim() === "") {
            errorLabel.text = "请输入API地址";
            errorLabel.visible = true;
            return;
        }

        if (modelField.text.trim() === "") {
            errorLabel.text = "请输入模型名称";
            errorLabel.visible = true;
            return;
        }

        // 保存配置
        saveSettings();

        // 调用后端开始翻译,传入 tableModel 数据
        var errorMsg = backend.start_translation(sourceLangCombo.currentIndex, apiUrlField.text, apiTokenField.text, modelField.text, promptArea.text, tableModel.getData());

        if (errorMsg !== "") {
            errorLabel.text = errorMsg;
            errorLabel.visible = true;
        } else {
            // 启动成功
            isTranslating = true;
            errorLabel.visible = false;
            progressBar.value = 0;
        }
    }

    // 更新语言列表
    function updateLanguageList() {
        languageListModel.clear();
        if (tableModel && tableModel.getHeaders) {
            var headers = tableModel.getHeaders();
            if (headers && headers.length > 1) {
                // 跳过第一个 "Key" 列,添加剩余的语言列
                for (var i = 1; i < headers.length; i++) {
                    languageListModel.append({
                        "text": headers[i]
                    });
                }
            }
        }
    }

    anchors.centerIn: parent
    closePolicy: Popup.NoAutoClose  // 点击外部不会关闭

    height: Math.min(Math.max(contentLayout.implicitHeight + 80, 700), Screen.height * 0.8)
    modal: true
    title: "一键翻译"

    // 自适应宽高，最大不超过屏幕的80%
    width: Math.min(Math.max(contentLayout.implicitWidth + 40, 650), Screen.width * 0.8)

    // 对话框关闭时重置状态
    onClosed: {
        isTranslating = false;
        errorLabel.visible = false;
        progressBar.value = 0;
        progressLabel.text = "准备翻译...";
        closeTimer.stop();
    }

    // 对话框打开时更新语言列表并加载配置
    onOpened: {
        updateLanguageList();
        loadSettings();
    }

    // ListModel 用于存储语言列表
    ListModel {
        id: languageListModel

    }

    // 最外层添加 ScrollView
    ScrollView {
        anchors.fill: parent
        clip: true

        ColumnLayout {
            id: contentLayout

            spacing: 15
            width: Math.max(500, parent.width)  // 最小宽度500

            // 源语言选择
            Label {
                font.bold: true
                text: "源语言 (要翻译的列):"
            }
            ComboBox {
                id: sourceLangCombo

                Layout.fillWidth: true
                enabled: !isTranslating
                model: languageListModel
                textRole: "text"
            }

            // API地址
            Label {
                font.bold: true
                text: "API地址:"
            }
            TextField {
                id: apiUrlField

                Layout.fillWidth: true
                enabled: !isTranslating
                placeholderText: "例如: https://api.openai.com/v1"
                text: "https://api.openai.com/v1"
            }

            // API Token
            Label {
                font.bold: true
                text: "API Token:"
            }
            TextField {
                id: apiTokenField

                Layout.fillWidth: true
                echoMode: TextInput.Password
                enabled: !isTranslating
                placeholderText: "输入您的API Token"
            }

            // 模型名称
            Label {
                font.bold: true
                text: "模型名称:"
            }
            TextField {
                id: modelField

                Layout.fillWidth: true
                enabled: !isTranslating
                placeholderText: "例如: gpt-3.5-turbo, gpt-4"
                text: "gpt-3.5-turbo"
            }

            // 翻译提示词
            Label {
                font.bold: true
                text: "翻译提示词 (Prompt):"
            }
            ScrollView {
                Layout.fillWidth: true
                Layout.minimumHeight: 100
                Layout.preferredHeight: 150
                clip: true

                TextArea {
                    id: promptArea

                    enabled: !isTranslating
                    placeholderText: "输入翻译提示词..."
                    text: "你是专业的游戏本地化翻译助手。\n请将以下文本翻译成简体中文。\n保持变量占位符不变(如{0}, {PlayerName}等),只返回翻译结果,不要解释。"
                    wrapMode: TextArea.Wrap
                }
            }

            // 错误提示
            Label {
                id: errorLabel

                Layout.fillWidth: true
                color: "red"
                visible: false
                wrapMode: Text.Wrap
            }

            // 进度条
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 5
                visible: isTranslating

                ProgressBar {
                    id: progressBar

                    Layout.fillWidth: true
                    from: 0
                    to: 100
                    value: 0
                }
                Label {
                    id: progressLabel

                    Layout.fillWidth: true
                    horizontalAlignment: Text.AlignHCenter
                    text: "准备翻译..."
                }
            }

            // 按钮行
            RowLayout {
                Layout.fillWidth: true
                spacing: 10

                Item {
                    Layout.fillWidth: true
                }
                Button {
                    highlighted: true
                    text: isTranslating ? "取消翻译" : "开始翻译"

                    onClicked: {
                        if (isTranslating) {
                            backend.cancel_translation();
                        } else {
                            startTranslation();
                        }
                    }
                }
                Button {
                    enabled: !isTranslating
                    text: "关闭"

                    onClicked: {
                        translateDialog.close();
                    }
                }
            }
        }
    }

    // 连接Backend信号
    Connections {
        function onRecordTranslated(recordIndex, translatedText) {
            // 单条记录翻译完成 - 仅用于显示进度信息,不刷新数据
            // 数据刷新统一在 onTranslationDataReady 中处理
        }

        function onTranslationDataReady(translatedData) {
            // 收到翻译后的完整数据,更新 tableModel
            backend.log("收到翻译后的数据,准备更新tableModel");
            if (tableModel) {
                // 使用翻译后的数据更新 tableModel
                tableModel.setTableData(tableModel.getHeaders(), translatedData);
                backend.log("tableModel已更新");
            }
        }

        function onTranslationCompleted(success, message) {
            isTranslating = false;

            if (success) {
                progressBar.value = 100;
                progressLabel.text = message;

                // 3秒后自动关闭对话框
                closeTimer.start();
            } else {
                errorLabel.text = message;
                errorLabel.visible = true;
            }
        }
        function onTranslationProgress(current, total, failed) {
            totalRecords = total;
            currentRecord = current;

            if (total > 0) {
                var succeeded = current - failed;
                progressBar.value = (current / total) * 100;
                progressLabel.text = "翻译中: " + current + " / " + total +
                                    " (成功:" + succeeded + ", 失败:" + failed + ", " +
                                    Math.round(progressBar.value) + "%)";
            }
        }
        function onTranslationStarted() {
            isTranslating = true;
            errorLabel.visible = false;
        }

        target: backend
    }

    // 自动关闭定时器
    Timer {
        id: closeTimer

        interval: 3000
        repeat: false

        onTriggered: {
            translateDialog.close();
        }
    }
}

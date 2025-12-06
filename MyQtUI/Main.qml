/*
 * Main.qml - I2L Translation Tool 主应用窗口
 *
 * 文件说明：
 * 应用程序主窗口和核心 UI 容器，管理数据表格的显示和编辑，
 * 处理文件打开/保存流程，与后端 Backend 通过 Qt Signals/Slots 进行通信。
 *
 * 主要组件：
 * - MenuBar: 应用菜单栏（打开、保存、一键翻译）
 * - TableView: 可编辑的数据表格
 * - FileDialog: 文件选择对话框
 * - CustomMessageDialog: 消息提示对话框
 * - TranslateDialog: 翻译功能对话框
 *
 * 数据流向：
 * 1. 用户打开 .assets 文件 → Backend 解析数据
 * 2. Backend 发出 onI2DataChanged 信号
 * 3. QML 接收信号，获取语言和记录数据
 * 4. 数据绑定到 CustomTableModel
 * 5. 用户编辑表格单元格
 * 6. 用户点击保存 → Backend 写入 .assets 文件
 *
 * 作者: tyt
 */

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs
import Qt.labs.qmlmodels
import MyQtUI.Models 1.0

ApplicationWindow {
    id: mainWindow

    height: Screen.height * 0.8
    title: "I2L Translation Tool"
    visible: true
    width: Screen.width * 0.8

    contentData: ColumnLayout {
        anchors.fill: parent
        anchors.margins: 10
        spacing: 10

        // 顶部状态栏
        Text {
            id: statusText

            Layout.fillWidth: true
            font.pixelSize: 14
            text: "未加载文件"
        }

        // 表格视图
        Rectangle {
            Layout.fillHeight: true
            Layout.fillWidth: true
            border.color: "#cccccc"
            border.width: 1

            HorizontalHeaderView {
                id: horizontalHeader

                anchors.left: tableView.left
                anchors.top: parent.top
                clip: true
                syncView: tableView

                delegate: Rectangle {
                    border.color: "#4CAF50"
                    border.width: 1
                    color: "#E8F5E9"
                    implicitHeight: 40
                    implicitWidth: column === 0 ? 250 : 180

                    Text {
                        anchors.centerIn: parent
                        anchors.margins: 5
                        color: "#2E7D32"
                        font.bold: true
                        font.pixelSize: 13
                        horizontalAlignment: Text.AlignHCenter
                        text: display
                        verticalAlignment: Text.AlignVCenter
                        wrapMode: Text.WordWrap
                    }
                }
            }

            TableView {
                id: tableView

                anchors.bottom: parent.bottom
                anchors.left: parent.left
                anchors.margins: 1
                anchors.right: parent.right
                anchors.top: horizontalHeader.bottom
                clip: true
                columnSpacing: 1
                rowSpacing: 1

                ScrollBar.horizontal: ScrollBar {
                }
                ScrollBar.vertical: ScrollBar {
                }
                delegate: Rectangle {
                    id: cellDelegate

                    border.color: "#e0e0e0"
                    border.width: 0.5
                    // 根据 isChanged 字段改变背景色
                    color: {
                        if (column !== 0 && model.isChanged === true) {
                            return "#ffffcc"; // 淡黄色表示已修改
                        }
                        return row % 2 === 0 ? "white" : "#f9f9f9";
                    }
                    implicitHeight: Math.max(40, column === 0 ? cellText.implicitHeight + 10 : cellInput.implicitHeight + 10)
                    implicitWidth: column === 0 ? 250 : 180

                    required property var model
                    required property bool selected

                    // 第一列显示为不可编辑文本
                    Text {
                        id: cellText

                        anchors.fill: parent
                        anchors.margins: 5
                        color: "#2c3e50"
                        font.bold: true
                        font.pixelSize: 12
                        text: display !== undefined ? display : ""
                        verticalAlignment: Text.AlignVCenter
                        visible: column === 0
                        wrapMode: Text.WrapAnywhere
                    }

                    // 其他列显示为可编辑的 TextEdit
                    TextEdit {
                        id: cellInput

                        anchors.fill: parent
                        anchors.margins: 5
                        color: "black"
                        font.pixelSize: 12
                        readOnly: false
                        selectByMouse: true
                        text: edit !== undefined ? edit : ""
                        verticalAlignment: Text.AlignVCenter
                        visible: column !== 0
                        wrapMode: Text.WrapAnywhere

                        onEditingFinished: {
                            if (column !== 0) {
                                // 将编辑后的值保存到模型
                                model.edit = text;
                            }
                        }
                    }
                    MouseArea {
                        anchors.fill: parent
                        cursorShape: column === 0 ? Qt.ArrowCursor : Qt.IBeamCursor
                        enabled: column === 0
                        hoverEnabled: true

                        onEntered: parent.color = "#e3f2fd"
                        onExited: {
                            if (column !== 0 && model.isChanged === true) {
                                parent.color = "#ffffcc";
                            } else {
                                parent.color = row % 2 === 0 ? "white" : "#f9f9f9";
                            }
                        }
                    }
                }
                model: CustomTableModel {
                    id: tableModel
                }
            }
            Text {
                anchors.centerIn: parent
                color: "gray"
                font.pixelSize: 14
                text: "请从菜单打开.assets文件"
                visible: tableModel.rowCount === 0
            }
        }
    }
    menuBar: MenuBar {
        Menu {
            title: "设置"

            MenuItem {
                text: "打开"

                onTriggered: openFileDialog.open()
            }
            MenuItem {
                text: "保存"

                onTriggered: {
                    try {
                        if (backend.check_can_save()) {
                            saveFileDialog.open();
                        } else {
                            customMessageDialog.messageText = "并未打开文件";
                            customMessageDialog.open();
                        }
                    } catch (error) {
                        backend.log(error)
                        console.error("保存检查失败:", error);
                        customMessageDialog.messageText = "保存检查失败: " + error;
                        customMessageDialog.open();
                    }
                }
            }
            MenuItem {
                text: "一键翻译"

                onTriggered: {
                    if (backend.has_I2()) {
                        translateDialog.open()
                    } else {
                        customMessageDialog.messageText = "请先打开一个.assets文件"
                        customMessageDialog.open()
                    }
                }
            }
        }
    }

    Component.onCompleted:
    // mainWindow.showMaximized()

    {}

    FileDialog {
        id: openFileDialog

        fileMode: FileDialog.OpenFile
        nameFilters: ["assets files (*.assets)"]
        title: "选择assets文件"

        onAccepted: {
            backend.open_file(selectedFile);
        }
    }
    FileDialog {
        id: saveFileDialog

        fileMode: FileDialog.SaveFile
        nameFilters: ["assets files (*.assets)"]
        title: "保存assets文件"

        onAccepted: {
            var tableData = tableModel.getData();
            backend.save_file(selectedFile, tableData);
            statusText.text = "文件已保存";
        }
    }
    CustomMessageDialog {
        id: customMessageDialog

        anchors.centerIn: parent
    }

    TranslateDialog {
        id: translateDialog

        anchors.centerIn: parent

        // 传递 tableModel 引用给对话框
        tableModel: tableModel
    }
    Connections {
        function onI2DataChanged() {
            console.log("I2 数据已更新");

            try {
                statusText.text = "加载中...";

                // 检查是否有数据
                if (!backend.has_I2()) {
                    statusText.text = "未加载文件";
                    tableModel.clear();
                    return;
                }

                // 获取语言列表
                var langs = backend.get_languages();
                console.log("语言数量:", langs.length);

                // 获取记录数据
                var records = backend.get_records();
                console.log("记录数量:", records.length);

                if (records && records.length > 0 && langs && langs.length > 0) {
                    // 准备表格数据 - 按照 CustomTableModel 注释的格式
                    var tableData = [];

                    // 第一行: 语言列表 ["Key", "语言1", "语言2", ...]
                    var langRow = ["Key"];
                    for (var i = 0; i < langs.length; i++) {
                        langRow.push(langs[i].name+"("+langs[i].code+")");
                    }

                    // 后续行: 每条记录 [key, value1, value2, ...]
                    for (var j = 0; j < records.length; j++) {
                        if (records[j] && records[j].key !== undefined) {
                            var recordRow = [records[j].key];

                            // 添加每种语言的值
                            for (var k = 0; k < langs.length && k < records[j].values.length; k++) {
                                recordRow.push(records[j].values[k] || {});
                            }

                            tableData.push(recordRow);
                        }
                    }

                    // 清空模型并重新加载数据
                    tableModel.setTableData(langRow,tableData);

                    statusText.text = "已加载 " + records.length + " 条记录 (" + langs.length + " 种语言)";
                    console.log("数据加载完成");
                } else {
                    tableModel.clear();
                    statusText.text = "文件中没有记录";
                }
            } catch (error) {
                console.error("更新数据时出错:", error);
                statusText.text = "加载失败: " + error;
                tableModel.clear();
            }
        }
        function onTriggerMessageDialog(message) {
            customMessageDialog.messageText = message;
            customMessageDialog.open();
        }

        target: backend
    }
}
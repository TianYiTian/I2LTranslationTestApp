"""
自定义表格模型模块

此模块实现了 Qt 的 QAbstractTableModel，用于在 QML TableView 中显示和编辑 I2 数据。

主要功能：
- 提供表格数据的行数、列数查询
- 实现数据的读取（data 方法）
- 实现数据的编辑（setData 方法）
- 支持数据更新和重置

数据结构：
- headers: 列表，第一个元素固定为 "Key"，后续为语言名称
- data: 二维列表，每行格式为 [key, {"data": str, "isChanged": bool}, ...]
  - 第一列：Key（本地化键名）
  - 其他列：各语言的翻译文本（字典格式，包含 data 和 isChanged 字段）

作者: tyt
"""

from PySide6.QtCore import QAbstractTableModel, Qt, QModelIndex, Slot


class CustomTableModel(QAbstractTableModel):
    # 定义自定义角色
    IsChangedRole = Qt.ItemDataRole.UserRole + 1

    def __init__(self, data=None, headers=None, parent=None):
        super().__init__(parent)
        self._data = data if data is not None else []
        self._headers = headers if headers is not None else []


    # 1. 必须实现：返回行数
    def rowCount(self, parent=QModelIndex()):
        # 对于表格模型，父索引无效时应返回数据行数
        return len(self._data) if not parent.isValid() else 0

    # 2. 必须实现：返回列数
    def columnCount(self, parent=QModelIndex()):
        return len(self._headers) if not parent.isValid() else 0

    # 3. 必须实现：返回特定索引和角色的数据
    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None

        row = index.row()
        col = index.column()

        if role == Qt.ItemDataRole.DisplayRole or role == Qt.ItemDataRole.EditRole:
            # 返回对应行列的数据
            return "%d:%s" %(row+1,self._data[row][col]) if col==0 else self._data[row][col]["data"]
        elif role == Qt.ItemDataRole.TextAlignmentRole:
            # 设置数据对齐方式（可选）
            return Qt.AlignmentFlag.AlignCenter
        elif role == self.IsChangedRole:
            # 返回 isChanged 字段
            if col > 0:
                return self._data[row][col].get("isChanged", False)
            return False
        return None

    # 4. 可选实现：返回水平和垂直表头数据
    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        # if role == Qt.ItemDataRole.DisplayRole:
        #     if orientation == Qt.Orientation.Horizontal:
        #         return self._headers[section]
        #     elif orientation == Qt.Orientation.Vertical:
        #         return str(section + 1)  # 行号从1开始
        if len(self._headers) > 0:
            return "语言/Languages" if section == 0 else self._headers[section]
        return None

    @Slot()
    def clear(self):
        self.beginResetModel()
        self._data.clear()
        self._headers.clear()
        self.endResetModel()

    @Slot(list, list)
    def setTableData(self, headers,data):
        """设置整个表格数据"""
        self.beginResetModel()
        self._data = data if data is not None else []
        self._headers = headers if headers is not None else []
        self.endResetModel()

    @Slot(result=list)
    def getData(self):
        """返回_data"""
        return self._data

    @Slot(result=list)
    def getHeaders(self):
        """返回所有 headers (语言列表)"""
        return self._headers

    # 5. 可选实现：设置项数据（使模型可编辑）
    def setData(self, index, value, role=Qt.ItemDataRole.EditRole):
        if not index.isValid():
            return False

        # 第一列（column 0）不可编辑
        if index.column() == 0:
            return False

        if role == Qt.ItemDataRole.EditRole:
            row = index.row()
            col = index.column()
            old_value = self._data[row][col]["data"]

            # 只有在数据真正改变时才更新
            if old_value != value:
                self._data[row][col]["data"] = value
                self._data[row][col]["isChanged"] = True
                # 关键：发出 dataChanged 信号通知视图更新，包含 IsChangedRole
                self.dataChanged.emit(index, index, [role, self.IsChangedRole])
                return True
            return False
        return False

    # 6. 可选实现：设置项标志（如使单元格可编辑）
    def flags(self, index):
        if not index.isValid():
            return Qt.ItemFlag.NoItemFlags

        # 第一列（column 0）只可选择，不可编辑
        if index.column() == 0:
            return Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled

        # 其他列可选择、可用且可编辑
        return Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsEditable

    # 7. 可选实现：暴露角色名称给 QML
    def roleNames(self):
        roles = super().roleNames()
        roles[self.IsChangedRole] = b'isChanged'
        return roles

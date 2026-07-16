import sys
from PySide6.QtWidgets import QDateTimeEdit
from PySide6.QtCore import QDateTime
import os
import shutil
import pymysql
import bcrypt
import hashlib
import random
from datetime import datetime
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QGroupBox, QFormLayout, QLineEdit, QDateEdit, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox,
    QLabel, QComboBox, QDialog, QDoubleSpinBox, QTextEdit,
    QCheckBox, QFrame, QGridLayout, QSizePolicy, QAbstractItemView,
    QGraphicsDropShadowEffect, QScrollArea, QFileDialog, QListWidget,
    QDialogButtonBox, QInputDialog, QSpinBox, QListWidgetItem
)
from PySide6.QtCore import Qt, QDate, QPoint, QTimer
from PySide6.QtPrintSupport import QPrinter, QPrintDialog
from PySide6.QtGui import QPainter, QFont, QColor, QPen, QBrush, QPalette

# ===================== 数据库配置=====================
DB_CONFIG = {
    "host": "127.0.0.1",
    "user": "root",
    "password": "123456",
    "database": "bill_db",
    "charset": "utf8mb4"
}
# 角色枚举映射 U.u_role
ROLE_NAMES = {
    "admin": "系统管理员",
    "leader": "项目组长",
    "manager": "部门主管",
    "employee": "普通员工",
    "finance": "财务经理"
}
# 报销申请状态 AP.ap_status
APPLY_STATE_NAMES = {
    "pending_first": "待初审",
    "pending_second": "终审中",
    "approved": "已通过",
    "rejected": "已驳回",
    "draft": "草稿",
    "cancelled": "已取消"
}
# 审批结果 AR.ar_res
AR_RES_NAMES = {
    "approved": "通过",
    "rejected": "驳回",
    "returned": "退回修改"
}
# 核销状态 AR.ar_stg
AR_STG_NAMES = {
    "pending": "未核销",
    "partial": "部分核销",
    "completed": "全额核销"
}
# 账单类型 BL.bl_type
BL_TYPE_NAMES = {
    "personal": "个人支出",
    "company": "企业常规支出",
    "project": "项目专项开销"
}
# 支付方式列表
PAYMENT_METHODS = ["现金", "银行转账", "微信支付", "支付宝"]
# 消费目的列表
CONSUMPTION_PURPOSES = ["日常办公", "客户招待", "出差开销", "项目采购"]
# ===================== 工具函数 =====================
def get_user_balance(user_id):
    with get_db() as conn:
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute("SELECT balance FROM User WHERE u_id = %s", (user_id,))
        row = cursor.fetchone()
        return float(row['balance']) if row else 0.0
def update_user_balance(user_id, amount, trans_type, related_ap_id=None, description=''):
    with get_db() as conn:
        cursor = conn.cursor()
        # 更新用户余额
        cursor.execute("UPDATE User SET balance = balance + %s WHERE u_id = %s", (amount, user_id))
        if cursor.rowcount == 0:
            raise ValueError("用户不存在")
        # 插入流水
        cursor.execute('''
            INSERT INTO WalletTransaction (user_id, amount, trans_type, related_ap_id, description)
            VALUES (%s, %s, %s, %s, %s)
        ''', (user_id, amount, trans_type, related_ap_id, description))
        conn.commit()
def anonymize_name(full_name: str) -> str:
    """姓名匿名化"""
    if not full_name:
        return ""
    if len(full_name) == 1:
        return full_name + "*"
    return full_name[0] + "*" * (len(full_name) - 1)
APP_STYLE = """
* {
    font-family: "Microsoft YaHei", "Segoe UI";
    font-size: 14px;
}
QFrame, QWidget#main_window QLabel{
    color: #172033;
}
QPushButton#ApproveButton, QPushButton#RejectButton{
    font-size:15px;
    padding: 6px 20px;
}
QMainWindow {
    background: #111827;
}
QDialog#RegisterDialog QComboBox {
    color:#172033 !important;
    background-color:#ffffff;
    border: 1px solid #d7dce3;
    border-radius: 8px;
    padding: 6px 10px;
}
QScrollArea {
    background-color: #e6f7ff;
    border: none;
}
QScrollArea > QWidget#qt_scrollarea_viewport{
    background-color: #e6f7ff;
}
QDialog#RegisterDialog QComboBox QAbstractItemView{
    color:#172033;
    background-color:#ffffff;
}
QDialog#LoginDialog, QDialog#RegisterDialog {
    background: #f4f7fb;
}
QMessageBox QLabel {
    color:#d62828 !important;
    font-size:17px;
    font-weight:bold;
}
QMessageBox {
    background-color:#e9f2fb;
}

QMessageBox QFrame#qt_msgbox_top {
    background-color:#1e3a8a;
}

QMessageBox QLabel#qt_msgbox_title {
    color:#ffffff !important;
    font-size:18px;
    font-weight:bold;
}
QMessageBox QPushButton{
    color:#ffffff !important;
    background-color:#2563eb;
    font-size:16px;
    font-weight:bold;
    padding:8px 22px;
}
QFrame#LoginCard, QFrame#RegisterCard, QFrame#FormCard, QFrame#TableCard, QFrame#AuditCard, QFrame#StatCard, QFrame#TopBar, QFrame#HomeActionCard, QFrame#HomePanelCard {
    background: #ffffff;
    border: 1px solid #e3eaf3;
    border-radius: 18px;
}
QFrame#HomeHeroCard {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #0f766e, stop:0.48 #2563eb, stop:1 #111827);
    border: none;
    border-radius: 18px;
}
QFrame#ChartCard {
    background: #ffffff;
    border: 1px solid #e3eaf3;
    border-radius: 18px;
}
QFrame#Sidebar {
    background: #111827;
    border-radius: 20px;
}
QFrame#LoginBrandPanel {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #0f766e, stop:0.55 #1d4ed8, stop:1 #111827);
    border-radius: 0px;
}
QWidget#LoginFormPanel {
    background: #ffffff;
}
QFrame#LoginTitleBar {
    background: #ffffff;
    border-bottom: 1px solid #e5edf6;
}
QFrame#LoginBody {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #f8fbff, stop:1 #eef4fb);
}
QFrame#LoginFormCard {
    background: #ffffff;
    border: 1px solid #e3eaf3;
    border-radius: 22px;
}
QLabel#LoginWindowTitle {
    color: #334155;
    font-size: 14px;
    font-weight: 600;
}
QLabel#LoginMainTitle {
    color: #0f172a;
    font-size: 30px;
    font-weight: 800;
}
QLabel#LoginMainSub {
    color: #64748b;
    font-size: 14px;
}
QPushButton#MinButton {
    background: transparent;
    color: #64748b;
    border: none;
    border-radius: 8px;
    padding: 6px 10px;
    font-size: 20px;
    font-weight: 500;
}
QPushButton#MinButton:hover {
    background: #f1f5f9;
    color: #0f172a;
}
QPushButton#MaxButton {
    background: transparent;
    color: #64748b;
    border: none;
    border-radius: 8px;
    padding: 6px 10px;
    font-size: 18px;
    font-weight: 500;
}
QPushButton#MaxButton:hover {
    background: #f1f5f9;
    color: #0f172a;
}
QPushButton#CloseButton {
    background: transparent;
    color: #64748b;
    border: none;
    border-radius: 8px;
    padding: 6px 10px;
    font-size: 22px;
    font-weight: 400;
}
QDialog#LoginDialog QLabel, QDialog#RegisterDialog QLabel{
    color:#111111 !important;
}
QLineEdit, QComboBox, QDateTimeEdit, QDoubleSpinBox, QTextEdit {
    background: #f8fafc;
    border: 1px solid #d7e1ee;
    border-radius: 10px;
    padding: 9px 11px;
    min-height: 32px;
    color:#172033;
}
QDialog#LoginDialog QLineEdit, QDialog#RegisterDialog QLineEdit{
    color:#111111;
    background:#ffffff;
    border-radius:6px;
    border:1px solid #d0d0d0;
}
QDialog#LoginDialog QPushButton, QDialog#RegisterDialog QPushButton{
    color:#111111 !important;
}
QPushButton#CloseButton:hover {
    background: #fee2e2;
    color: #991b1b;
}
QFrame#NavItem {
    background: transparent;
    border-radius: 12px;
}
QFrame#NavItemActive {
    background: #243044;
    border: 1px solid #334155;
    border-radius: 12px;
}
QPushButton#NavItem {
    background: transparent;
    color: #cbd5e1;
    border: none;
    border-radius: 12px;
    padding: 14px 18px;
    text-align: left;
    font-size: 15px;
    font-weight: 600;
}
QPushButton#NavItem:hover {
    background: #1f2937;
    color: #ffffff;
}
QPushButton#NavItemActive {
    background: #243044;
    color: #ffffff;
    border: 1px solid #334155;
    border-radius: 12px;
    padding: 14px 18px;
    text-align: left;
    font-size: 15px;
    font-weight: 700;
}
QFrame#UserBadge {
    background: #1f2937;
    border: 1px solid #374151;
    border-radius: 14px;
}
QLabel#BrandTitle {
    color: #ffffff;
    font-size: 24px;
    font-weight: 700;
}
QLabel#BrandSub {
    color: #b8c4d8;
    font-size: 13px;
}
QLabel#PageTitle {
    color: #172033;
    font-size: 25px;
    font-weight: 700;
}
QLabel#PageSub {
    color: #667085;
    font-size: 13px;
}
QLabel#SectionTitle {
    color: #172033;
    font-size: 18px;
    font-weight: 700;
}
QLabel#LoginHeroTitle {
    color: #ffffff;
    font-size: 24px;
    font-weight: 700;
}
QLabel#LoginHeroSub {
    color: #dbeafe;
    font-size: 13px;
}
QLabel#StatValue {
    color: #111827;
    font-size: 24px;
    font-weight: 700;
}
QLabel#StatLabel {
    color: #6b7280;
    font-size: 12px;
}
QLabel#StatAccentBlue {
    color: #2563eb;
    font-size: 12px;
    font-weight: 700;
}
QLabel#StatAccentGreen {
    color: #059669;
    font-size: 12px;
    font-weight: 700;
}
QLabel#StatAccentAmber {
    color: #d97706;
    font-size: 12px;
    font-weight: 700;
}
QLabel#StatAccentPurple {
    color: #7c3aed;
    font-size: 12px;
    font-weight: 700;
}
QLabel#MutedText {
    color: #6b7280;
    font-size: 12px;
}
QLabel#HomeKicker {
    color: #bfdbfe;
    font-size: 12px;
    font-weight: 700;
}
QLabel#HomeHeroTitle {
    color: #ffffff;
    font-size: 30px;
    font-weight: 800;
}
QLabel#HomeHeroSub {
    color: #e5f2ff;
    font-size: 14px;
}
QLabel#HomeActionTitle {
    color: #172033;
    font-size: 17px;
    font-weight: 800;
}
QLabel#HomeActionSub {
    color: #667085;
    font-size: 12px;
}
QLabel#HomeStatus {
    color: #1f2937;
    font-size: 15px;
    font-weight: 700;
}
QLabel#SidebarText {
    color: #edf4ff;
    font-size: 13px;
}
QLabel#NavText {
    color: #cbd5e1;
    font-size: 14px;
    font-weight: 600;
}
QLabel#NavTextActive {
    color: #ffffff;
    font-size: 14px;
    font-weight: 700;
}
QLabel#BadgeText {
    color: #d1d5db;
    font-size: 12px;
}
QLineEdit, QComboBox, QDateEdit, QDoubleSpinBox, QTextEdit {
    background: #f8fafc;
    border: 1px solid #d7e1ee;
    border-radius: 10px;
    padding: 9px 11px;
    min-height: 24px;
    color:#172033;
}
QListWidget {
    background: #f8fafc;
    border: 1px solid #d7e1ee;
    border-radius: 10px;
    padding: 8px;
}
QTextEdit {
    min-height: 92px;
}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QDoubleSpinBox:focus, QTextEdit:focus {
    border: 1px solid #2563eb;
    background: #ffffff;
}
QPushButton {
    border: none;
    border-radius: 11px;
    padding: 10px 14px;
    font-weight: 600;
}
QPushButton#PrimaryButton {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2563eb, stop:1 #0f766e);
    color: #ffffff;
}
QPushButton#PrimaryButton:hover {
    background: #1d4ed8;
}
QPushButton#SecondaryButton {
    background: #eef4fb;
    color: #1f3b68;
}
QPushButton#SecondaryButton:hover {
    background: #dbe7f6;
}
QPushButton#GhostButton {
    background: #f8fafc;
    color: #475569;
    border: 1px solid #dbe5ef;
}
QPushButton#ApproveButton {
    background: #dcfce7;
    color: #166534;
}
QPushButton#RejectButton {
    background: #fee2e2;
    color: #991b1b;
}
QCheckBox {
    color: #334155;
    spacing: 8px;
}
QTableWidget {
    background: #ffffff;
    border: none;
    gridline-color: #f1f5f9;
    selection-background-color: #dbeafe;
    selection-color: #111827;
    alternate-background-color: #fbfdff;
}
QHeaderView::section {
    background: #f8fafc;
    color: #334155;
    border: none;
    border-bottom: 1px solid #dbe5ef;
    padding: 12px;
    font-weight: 700;
}
QTableCornerButton::section {
    background: #f1f5f9;
    border: none;
}
"""



# ===================== 前端架构=====================
def set_app_style(app):
    app.setStyleSheet(APP_STYLE)


def add_shadow(widget, blur=26, y=8, color=(18, 31, 53, 34)):
    shadow = QGraphicsDropShadowEffect(widget)
    shadow.setBlurRadius(blur)
    shadow.setOffset(0, y)
    shadow.setColor(QColor(*color))
    widget.setGraphicsEffect(shadow)


class ChartCard(QFrame):
    def __init__(self, title, chart_type):
        super().__init__()
        self.title = title
        self.chart_type = chart_type
        self.data = []
        self.setObjectName("ChartCard")
        self.setMinimumHeight(260)
        add_shadow(self, blur=18, y=5, color=(18, 31, 53, 24))

    def set_data(self, data):
        # 过滤掉零值数据
        filtered = [(str(k), float(v or 0)) for k, v in data if float(v or 0) > 0]
        if not filtered:
            self.data = []
            self.update()
            return

        MAX_POINTS = 30  # 最大显示点数，超过则抽样
        if len(filtered) > MAX_POINTS:
            # 均匀抽样，保留首尾
            step = len(filtered) / (MAX_POINTS - 1)
            indices = [0] + [int(step * i) for i in range(1, MAX_POINTS - 1)] + [len(filtered) - 1]
            # 去重并排序
            indices = sorted(set(indices))
            self.data = [filtered[i] for i in indices]
        else:
            self.data = filtered
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QColor("#172033"))
        title_font = QFont("Microsoft YaHei", 11, QFont.Bold)
        painter.setFont(title_font)
        painter.drawText(22, 34, self.title)

        if not self.data:
            painter.setFont(QFont("Microsoft YaHei", 10))
            painter.setPen(QColor("#94a3b8"))
            painter.drawText(self.rect(), Qt.AlignCenter, "暂无消费数据")
            return

        if self.chart_type == "line":
            self._draw_line(painter)
        elif self.chart_type == "bar":
            self._draw_bar(painter)
        else:
            self._draw_pie(painter)

    def _plot_rect(self):
        return 52, 62, max(120, self.width() - 86), max(120, self.height() - 110)

    def _draw_line(self, painter):
        x, y, w, h = self._plot_rect()
        values = [v for _, v in self.data]
        max_value = max(values) or 1
        painter.setPen(QPen(QColor("#d7e1ee"), 1))
        painter.drawLine(x, y + h, x + w, y + h)
        painter.drawLine(x, y, x, y + h)
        painter.setFont(QFont("Microsoft YaHei", 8))
        painter.setPen(QColor("#64748b"))
        painter.drawText(12, y + 8, f"{max_value:.0f}")
        painter.drawText(12, y + h, "0")

        points = []
        n = len(self.data)
        for i, (_, value) in enumerate(self.data):
            px = x + (w / max(1, n - 1)) * i
            py = y + h - (value / max_value) * h
            points.append((px, py))

        painter.setPen(QPen(QColor("#2563eb"), 3))
        for i in range(len(points) - 1):
            painter.drawLine(int(points[i][0]), int(points[i][1]), int(points[i + 1][0]), int(points[i + 1][1]))

        painter.setBrush(QColor("#2563eb"))
        painter.setPen(QPen(QColor("#ffffff"), 2))
        for px, py in points:
            painter.drawEllipse(int(px - 4), int(py - 4), 8, 8)

        painter.setPen(QColor("#64748b"))
        labels = [self.data[0][0]]
        if len(self.data) > 1:
            labels.append(self.data[-1][0])
        painter.drawText(x, y + h + 24, labels[0][-5:])
        if len(labels) > 1:
            painter.drawText(x + w - 48, y + h + 24, labels[1][-5:])

    def _draw_bar(self, painter):
        data = self.data[:6]
        x, y, w, h = self._plot_rect()
        max_value = max(v for _, v in data) or 1
        bar_gap = 16
        bar_w = max(18, (w - bar_gap * (len(data) + 1)) / max(1, len(data)))
        colors = ["#2563eb", "#0f766e", "#f59e0b", "#7c3aed", "#ef4444", "#0891b2"]
        painter.setPen(QPen(QColor("#d7e1ee"), 1))
        painter.drawLine(x, y + h, x + w, y + h)
        painter.setFont(QFont("Microsoft YaHei", 8))
        for i, (label, value) in enumerate(data):
            bx = x + bar_gap + i * (bar_w + bar_gap)
            bh = max(4, (value / max_value) * (h - 28))
            by = y + h - bh
            painter.setBrush(QColor(colors[i % len(colors)]))
            painter.setPen(Qt.NoPen)
            painter.drawRoundedRect(int(bx), int(by), int(bar_w), int(bh), 6, 6)
            painter.setPen(QColor("#334155"))
            painter.drawText(int(bx), int(by - 8), f"{value:.0f}")
            painter.setPen(QColor("#64748b"))
            painter.drawText(int(bx - 4), int(y + h + 22), str(label)[:4])

    def _draw_pie(self, painter):
        data = self.data[:6]
        total = sum(v for _, v in data) or 1
        colors = ["#2563eb", "#0f766e", "#f59e0b", "#7c3aed", "#ef4444", "#0891b2"]
        size = min(self.width() * 0.42, self.height() - 96)
        x = 42
        y = 66
        start = 90 * 16
        for i, (_, value) in enumerate(data):
            span = int(-value / total * 360 * 16)
            painter.setBrush(QBrush(QColor(colors[i % len(colors)])))
            painter.setPen(Qt.NoPen)
            painter.drawPie(int(x), int(y), int(size), int(size), start, span)
            start += span

        legend_x = int(x + size + 30)
        legend_y = int(y + 8)
        painter.setFont(QFont("Microsoft YaHei", 9))
        for i, (label, value) in enumerate(data):
            ly = legend_y + i * 28
            painter.setBrush(QColor(colors[i % len(colors)]))
            painter.setPen(Qt.NoPen)
            painter.drawRoundedRect(legend_x, ly, 12, 12, 3, 3)
            painter.setPen(QColor("#334155"))
            percent = value / total * 100
            painter.drawText(legend_x + 20, ly + 12, f"{label}  {percent:.1f}%")

def get_db():
    conn = pymysql.connect(**DB_CONFIG)
    return conn


def init_db():
    conn = pymysql.connect(
        host=DB_CONFIG["host"],
        user=DB_CONFIG["user"],
        password=DB_CONFIG["password"],
        charset=DB_CONFIG["charset"]
    )
    cursor = conn.cursor()
    cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_CONFIG['database']} CHARACTER SET utf8mb4;")
    conn.close()

    with get_db() as conn:
        cursor = conn.cursor()

        cursor.execute("SET FOREIGN_KEY_CHECKS=0;")
        # 1. 企业 Enterprise
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS Enterprise (
            e_id INT PRIMARY KEY AUTO_INCREMENT COMMENT '企业编号',
            e_name VARCHAR(100) NOT NULL UNIQUE COMMENT '企业名称',
            e_addr VARCHAR(255) COMMENT '企业地址',
            e_phone VARCHAR(20) COMMENT '企业联系电话'
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        ''')
        # 2. 用户 User
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS User (
            u_id INT PRIMARY KEY AUTO_INCREMENT COMMENT '用户编号',
            u_acc VARCHAR(50) NOT NULL UNIQUE COMMENT '登录账号',
            u_name VARCHAR(50) NOT NULL COMMENT '姓名',
            u_pwd VARCHAR(255) NOT NULL COMMENT '密码',
            u_phone CHAR(20) COMMENT '手机号',
            u_role ENUM('admin','leader','manager','employee','finance') NOT NULL DEFAULT 'employee' COMMENT '角色类型',
            e_id INT NOT NULL COMMENT '所属企业',
            leader_uid INT NULL COMMENT '直属组长ID',
            dept_id INT NULL COMMENT '所属部门ID',
            balance DECIMAL(15,2) NOT NULL DEFAULT 0.00 COMMENT '账户余额',
            FOREIGN KEY (e_id) REFERENCES Enterprise(e_id),
            FOREIGN KEY (leader_uid) REFERENCES User(u_id),
            FOREIGN KEY (dept_id) REFERENCES Department(dept_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        ''')
        # 3. 资金流水表  WalletTransaction
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS WalletTransaction (
            trans_id INT PRIMARY KEY AUTO_INCREMENT,
            user_id INT NOT NULL,
            amount DECIMAL(15,2) NOT NULL,
            trans_type ENUM('approval','withdraw','recover') NOT NULL,
            related_ap_id INT NULL,
            description VARCHAR(255) DEFAULT '',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES User(u_id),
            FOREIGN KEY (related_ap_id) REFERENCES Application(ap_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        ''')
        # 4. 预算 Budget
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS Budget (
            bud_id INT PRIMARY KEY AUTO_INCREMENT COMMENT '预算编号',
            bud_total DECIMAL(15,2) NOT NULL CHECK(bud_total>0) COMMENT '预算总额',
            bud_warn DECIMAL(15,2) NOT NULL COMMENT '预警阈值',
            bud_remain DECIMAL(15,2) DEFAULT 0.00 COMMENT '剩余额度',
            dept_id INT NOT NULL COMMENT '所属部门',
            FOREIGN KEY (dept_id) REFERENCES Department(dept_id),
            UNIQUE KEY uk_dept_budget (dept_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        ''')
        # 5. 报销申请 Application
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS Application (
            ap_id INT PRIMARY KEY AUTO_INCREMENT COMMENT '申请编号',
            bl_name VARCHAR(100) DEFAULT '' COMMENT '账单名称',
            ap_amt DECIMAL(15,2) NOT NULL CHECK(ap_amt>0) COMMENT '申请金额',
            ap_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '申请时间',
            u_prop INT NOT NULL COMMENT '申请人ID',
            u_recv INT NOT NULL COMMENT '收款人ID',
            first_audit_uid INT NULL COMMENT '初审负责人用户ID',
            second_audit_uid INT NULL COMMENT '终审财务经理ID',
            ap_audit_step ENUM('draft','pending_first','pending_second','approved','rejected','cancelled') NOT NULL DEFAULT 'draft' COMMENT '审批阶段',
            bl_type VARCHAR(32) NOT NULL COMMENT '账单类型枚举key',
            pl_name VARCHAR(100) NOT NULL,
            py_name VARCHAR(50) NOT NULL COMMENT '支付方式名称',
            bl_time DATETIME NOT NULL COMMENT '填报消费时间',
            bl_rmk TEXT COMMENT '备注说明',
            ctg_name VARCHAR(50) NOT NULL DEFAULT '' COMMENT '消费目的名称',
            FOREIGN KEY (u_prop) REFERENCES User(u_id),
            FOREIGN KEY (u_recv) REFERENCES User(u_id),
            FOREIGN KEY (first_audit_uid) REFERENCES User(u_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        ''')
        # 6. 审批记录 Audit
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS Audit (
            ar_id INT PRIMARY KEY AUTO_INCREMENT COMMENT '审批编号',
            ar_opn TEXT COMMENT '审批意见',
            ar_res ENUM('approved','rejected','returned') NOT NULL COMMENT '审批结果',
            ar_stg ENUM('pending','partial','completed') DEFAULT 'pending' COMMENT '核销状态',
            ap_id INT NOT NULL,
            u_aud INT NOT NULL,
            bud_id INT NOT NULL,
            FOREIGN KEY (ap_id) REFERENCES Application(ap_id),
            FOREIGN KEY (u_aud) REFERENCES User(u_id),
            FOREIGN KEY (bud_id) REFERENCES Budget(bud_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        ''')
        # 7. 消费账单 Bill
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS Bill (
            bl_id INT PRIMARY KEY AUTO_INCREMENT COMMENT '账单编号',
            bl_time DATETIME NOT NULL COMMENT '消费时间',
            bl_amt DECIMAL(15,2) NOT NULL CHECK(bl_amt>0) COMMENT '消费金额',
            bl_type ENUM('personal','company','project') NOT NULL DEFAULT 'personal' COMMENT '账单类型',
            bl_rmk TEXT COMMENT '备注',
            ap_id INT NOT NULL,
            pl_name VARCHAR(100) NOT NULL,
            py_name VARCHAR(50) NOT NULL COMMENT '支付方式名称',
            ctg_name VARCHAR(50) NOT NULL COMMENT '消费目的名称',
            FOREIGN KEY (ap_id) REFERENCES Application(ap_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        ''')
        # 8. 部门表 Department
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS Department (
            dept_id INT PRIMARY KEY AUTO_INCREMENT COMMENT '部门编号',
            dept_name VARCHAR(100) NOT NULL COMMENT '部门名称',
            leader_uid INT NULL COMMENT '部门负责人（组长/主管）用户ID',
            FOREIGN KEY (leader_uid) REFERENCES User(u_id),
            UNIQUE KEY uk_dept_name (dept_name)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        ''')
        # 9. 审核流程表 ApprovalFlow
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS ApprovalFlow (
            flow_id INT PRIMARY KEY AUTO_INCREMENT COMMENT '流程编号',
            ap_id INT NULL COMMENT '关联报销申请ID',
            first_auditor_uid INT NULL COMMENT '初审人用户ID',
            second_auditor_uid INT NULL COMMENT '终审人用户ID',
            FOREIGN KEY (first_auditor_uid) REFERENCES User(u_id),
            FOREIGN KEY (second_auditor_uid) REFERENCES User(u_id),
            UNIQUE KEY uk_ap_id (ap_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        ''')
        # 10. 附件 Attachment
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS Attachment (
            att_id INT PRIMARY KEY AUTO_INCREMENT COMMENT '附件编号',
            ap_id INT NOT NULL COMMENT '所属报销申请ID',
            file_name VARCHAR(255) NOT NULL COMMENT '原始文件名',
            file_path VARCHAR(500) NOT NULL COMMENT '服务器存储路径',
            file_size INT COMMENT '文件大小（字节）',
            mime_type VARCHAR(100) COMMENT '文件MIME类型',
            upload_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '上传时间',
            uploaded_by INT NOT NULL COMMENT '上传人ID',
            FOREIGN KEY (ap_id) REFERENCES Application(ap_id) ON DELETE CASCADE,
            FOREIGN KEY (uploaded_by) REFERENCES User(u_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        ''')

        # 初始化数据
        cursor.execute("SELECT COUNT(*) FROM Department")
        dept_count = cursor.fetchone()[0]

        if dept_count == 0:
            # 1. 插入企业（使用 IGNORE 防止重复，但此时企业可能已有数据，无所谓）
            cursor.execute("INSERT IGNORE INTO Enterprise(e_name, e_addr, e_phone) VALUES('星光实业', '灵川', '0773-1234567')")
            # 如果企业已存在但电话为空，更新电话
            cursor.execute(
                "UPDATE Enterprise SET e_phone = '0773-1234567' WHERE e_name = '星光实业' AND (e_phone IS NULL OR e_phone = '')"
            )

            # 2. 获取所有企业ID，按 e_id 升序排列，确保插入顺序一致
            cursor.execute("SELECT e_id FROM Enterprise LIMIT 1")
            e_id = cursor.fetchone()[0]

            # 3. 为每个企业插入部门（此时表为空，直接使用 INSERT 即可）
            dept_names = ['开发部', '安全部', '财务部', '人事部']
            for dept_name in dept_names:
                cursor.execute(
                    "INSERT IGNORE INTO Department(dept_name, leader_uid) VALUES (%s, NULL)",
                    (dept_name,)
                )


            # 4. 为每个企业的每个部门插入预算
            cursor.execute("SELECT dept_id FROM Department")
            depts = cursor.fetchall()
            for dept in depts:
                cursor.execute(
                    "INSERT INTO Budget(bud_total, bud_warn, bud_remain, dept_id) VALUES(100000, 10000, 100000, %s)",
                    (dept[0],)
                )

            # 5. 管理员用户
            cursor.execute("SELECT COUNT(*) FROM User WHERE u_acc = 'admin'")
            if cursor.fetchone()[0] == 0:
                admin_pwd = hash_password("123456")
                cursor.execute(
                    "INSERT INTO User(u_acc,u_name,u_pwd,u_role,e_id) VALUES('admin','系统管理员',%s,'admin',1)",
                    (admin_pwd,))

        cursor.execute("SET FOREIGN_KEY_CHECKS=1;")
        conn.commit()

# ===================== 密码工具 =====================
def hash_password(raw_pwd: str) -> str:
    raw_bytes = raw_pwd.encode("utf-8")
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(raw_bytes, salt).decode("utf-8")

def verify_password(raw_pwd: str, hashed_pwd: str) -> bool:
    return bcrypt.checkpw(raw_pwd.encode("utf-8"), hashed_pwd.encode("utf-8"))

# ===================== 用户操作 =====================

def user_register(u_name, u_acc, raw_password, u_role, e_id, phone, leader_uid=None, dept_id=None):
    try:
        pwd_hash = hash_password(raw_password)
        if u_role == "employee":
            if leader_uid is None:
                return -1
            leader_list = get_leader_by_eid(e_id)
            valid_leader_ids = [row["u_id"] for row in leader_list]
            if leader_uid not in valid_leader_ids:
                return -2
            with get_db() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT dept_id FROM User WHERE u_id = %s", (leader_uid,))
                row = cursor.fetchone()
                if row and row[0] is not None:
                    dept_id = row[0]
        else:
            if leader_uid is not None:
                return -3
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO User(u_name,u_acc,u_pwd,u_role,e_id,u_phone,leader_uid,dept_id) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                (u_name, u_acc, pwd_hash, u_role, e_id, phone, leader_uid, dept_id)
            )
            conn.commit()
            return cursor.lastrowid
    except pymysql.IntegrityError:
        return None
def user_login(account, raw_password):
    with get_db() as conn:
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute("SELECT * FROM User WHERE u_acc=%s", (account,))
        user = cursor.fetchone()
        if not user:
            return None
        if verify_password(raw_password, user["u_pwd"]):
            return user
        return None
# 获取指定企业内所有组长（leader角色），供员工注册下拉选择组长
def get_leader_by_eid(target_eid:int):
    with get_db() as conn:
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute('''
        SELECT u_id,u_name FROM User
        WHERE e_id=%s AND u_role='leader'
        ''', (target_eid,))
        return cursor.fetchall()
# ===================== 录入选项查询 =====================
# 获取企业列表E
def get_E():
    with get_db() as conn:
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute("SELECT * FROM Enterprise")
        return cursor.fetchall()
# 获取所有用户U
def get_U_all():
    with get_db() as conn:
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute("SELECT * FROM User")
        return cursor.fetchall()
# 消费场所PL
def get_PL():
    with get_db() as conn:
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute("SELECT * FROM Place")
        return cursor.fetchall()
# 支付方式PY
def get_PY():
    return [{"py_name": name} for name in PAYMENT_METHODS]

def get_CTG():
    return [{"ctg_name": name} for name in CONSUMPTION_PURPOSES]
# 根据企业查预算BUD
def get_BUD_by_dept_id(dept_id):
    with get_db() as conn:
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute("SELECT * FROM Budget WHERE dept_id=%s", (dept_id,))
        return cursor.fetchone()
def delete_application(ap_id):
    """删除报销申请及其关联数据（Bill, Audit, ApprovalFlow, Attachment 自动级联）"""
    with get_db() as conn:
        cursor = conn.cursor()
        # 先删除 ApprovalFlow（外键无级联）
        cursor.execute("DELETE FROM ApprovalFlow WHERE ap_id = %s", (ap_id,))
        # 删除 Audit（外键无级联）
        cursor.execute("DELETE FROM Audit WHERE ap_id = %s", (ap_id,))
        # 删除 Bill（外键无级联）
        cursor.execute("DELETE FROM Bill WHERE ap_id = %s", (ap_id,))
        # 删除 Application（Attachment 有 ON DELETE CASCADE，自动删除）
        cursor.execute("DELETE FROM Application WHERE ap_id = %s", (ap_id,))
        conn.commit()


# ===================== 账单、报销、审批业务 =====================
def add_BL(bl_time, bl_amt, bl_type, bl_rmk, ap_id, pl_name, py_name, ctg_name):   # pl_name
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('''
        INSERT INTO Bill(bl_time, bl_amt, bl_type, bl_rmk, ap_id, pl_name, py_name, ctg_name)
        VALUES(%s,%s,%s,%s,%s,%s,%s,%s)
        ''', (bl_time, bl_amt, bl_type, bl_rmk, ap_id, pl_name, py_name, ctg_name))
        conn.commit()
        return cursor.lastrowid

# 查询当前用户关联账单
def query_BL_by_uid(uid):
    with get_db() as conn:
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        sql = '''
        SELECT bl.*, ap.ap_audit_step
        FROM Bill bl
        LEFT JOIN Application ap ON bl.ap_id = ap.ap_id
        WHERE ap.u_prop = %s
        ORDER BY bl.bl_time DESC
        '''
        cursor.execute(sql, (uid,))
        return cursor.fetchall()
def add_AP(ap_amt, u_prop, u_recv, bl_type, pl_name, py_name, bl_time, bl_rmk, bl_name, ctg_name, ap_audit_step="draft"):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('''
        INSERT INTO Application(ap_amt, u_prop, u_recv, ap_audit_step, bl_type, pl_name, py_name, bl_time, bl_rmk, bl_name, ctg_name)
        VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        ''', (ap_amt, u_prop, u_recv, ap_audit_step, bl_type, pl_name, py_name, bl_time, bl_rmk, bl_name, ctg_name))
        conn.commit()
        return cursor.lastrowid

def update_AP(ap_id, ap_amt, ap_audit_step, bl_type, pl_name, py_name, bl_time, bl_rmk, bl_name, ctg_name):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('''
        UPDATE Application SET ap_amt=%s, ap_audit_step=%s, bl_type=%s, pl_name=%s, py_name=%s, bl_time=%s, bl_rmk=%s, bl_name=%s, ctg_name=%s
        WHERE ap_id=%s
        ''', (ap_amt, ap_audit_step, bl_type, pl_name, py_name, bl_time, bl_rmk, bl_name, ctg_name, ap_id))
        conn.commit()

# 查询本人报销单
def query_user_AP(uid):
    with get_db() as conn:
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute("""
            SELECT ap.*, 
                   u.u_name AS prop_name,
                   uf1.u_name AS first_auditor_name,
                   uf2.u_name AS second_auditor_name,
                   (SELECT ar_opn FROM Audit WHERE ap_id = ap.ap_id AND u_aud = ap.first_audit_uid ORDER BY ar_id LIMIT 1) AS first_audit_opinion,
                   (SELECT ar_opn FROM Audit WHERE ap_id = ap.ap_id AND u_aud = ap.second_audit_uid ORDER BY ar_id LIMIT 1) AS second_audit_opinion
            FROM Application ap
            LEFT JOIN User u ON ap.u_prop = u.u_id
            LEFT JOIN ApprovalFlow af ON ap.ap_id = af.ap_id
            LEFT JOIN User uf1 ON af.first_auditor_uid = uf1.u_id
            LEFT JOIN User uf2 ON af.second_auditor_uid = uf2.u_id
            WHERE ap.u_prop = %s
            ORDER BY ap.ap_time DESC
        """, (uid,))
        return cursor.fetchall()
# 组长单人查询
def query_AP_by_eid(audit_user_id:int):
    with get_db() as conn:
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        sql = '''
        SELECT ap.*, up.u_name as prop_name, ur.u_name as recv_name
        FROM Application ap
        LEFT JOIN User up ON ap.u_prop = up.u_id
        LEFT JOIN User ur ON ap.u_recv = ur.u_id
        WHERE ap.ap_audit_step='pending_first' AND ap.first_audit_uid=%s
        '''
        cursor.execute(sql, (audit_user_id,))
        return cursor.fetchall()
# 主管查询本企业全部大额待初审单据
def query_AP_manager_all():
    with get_db() as conn:
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        sql = '''
        SELECT ap.*, up.u_name as prop_name, ur.u_name as recv_name
        FROM Application ap
        LEFT JOIN User up ON ap.u_prop = up.u_id
        LEFT JOIN User ur ON ap.u_recv = ur.u_id
        WHERE ap.ap_audit_step='pending_first' AND ap.first_audit_uid IS NULL
        '''
        cursor.execute(sql)
        return cursor.fetchall()
# 财务经理查询终审中单据
# 财务经理查询本企业全部初审完成、待终审单据
def query_AP_for_finance():
    with get_db() as conn:
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        sql = '''
        SELECT ap.*, up.u_name as prop_name, ur.u_name as recv_name
        FROM Application ap
        LEFT JOIN User up ON ap.u_prop = up.u_id
        LEFT JOIN User ur ON ap.u_recv = ur.u_id
        WHERE ap.ap_audit_step='pending_second'
        '''
        cursor.execute(sql)
        return cursor.fetchall()
def add_AR(ap_id, u_aud, bud_id, ar_opn, ar_res):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('''
        INSERT INTO Audit(ap_id, u_aud, bud_id, ar_opn, ar_res) VALUES(%s,%s,%s,%s,%s)
        ''', (ap_id, u_aud, bud_id, ar_opn, ar_res))
        conn.commit()
def get_staff_leader_uid(staff_uid:int):
    with get_db() as conn:
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute("SELECT leader_uid FROM User WHERE u_id = %s", (staff_uid,))
        res = cursor.fetchone()
        return res["leader_uid"] if res else None
# ===================== 注册窗口 =====================
class RegisterDialog(QDialog):
    def __init__(self, e_list):
        super().__init__()
        self.e_list = e_list
        self.setWindowTitle("账号注册")
        self.setObjectName("RegisterDialog")
        self.setWindowFlags(Qt.Window | Qt.WindowMinimizeButtonHint | Qt.WindowMaximizeButtonHint | Qt.WindowCloseButtonHint)
        self.resize(720, 760)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        card = QFrame()
        card.setObjectName("LoginFormCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(70, 50, 70, 46)
        card_layout.setSpacing(16)

        title = QLabel("创建系统账号")
        title.setObjectName("LoginMainTitle")
        sub = QLabel("用于进入账单管理系统")
        sub.setObjectName("LoginMainSub")
        title.setAlignment(Qt.AlignCenter)
        sub.setAlignment(Qt.AlignCenter)
        card_layout.addWidget(title)
        card_layout.addWidget(sub)
        card_layout.addSpacing(12)

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("请输入姓名")
        self.acc_edit = QLineEdit()
        self.acc_edit.setPlaceholderText("请输入登录账号")
        self.pwd_edit = QLineEdit()
        self.pwd_edit.setEchoMode(QLineEdit.Password)
        self.pwd_edit.setPlaceholderText("至少 6 位密码")
        self.phone_edit = QLineEdit()
        self.phone_edit.setPlaceholderText("请输入手机号")
        self.role_box = QComboBox()
        role_options = [
            ("employee", "企业员工"),
            ("leader", "项目组长"),
            ("manager", "部门主管"),
            ("finance", "财务经理"),
            ("admin", "系统管理员")
        ]
        for key, text in role_options:
            self.role_box.addItem(text, key)
        # 直属组长下拉框
        self.leader_box = QComboBox()
        self.leader_box.setPlaceholderText("请选择直属组长")
        self.dept_box = QComboBox()
        self.dept_box.setPlaceholderText("请选择部门")
        self.leader_label = QLabel("直属组长")
        self.dept_label = QLabel("所属部门")
        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignLeft)
        form.setFormAlignment(Qt.AlignTop)
        form.setVerticalSpacing(12)
        form.addRow("姓名", self.name_edit)
        form.addRow("登录账号", self.acc_edit)
        form.addRow("登录密码", self.pwd_edit)
        form.addRow("手机号", self.phone_edit)
        form.addRow("用户角色", self.role_box)
        form.addRow(self.leader_label, self.leader_box)
        form.addRow(self.dept_label, self.dept_box)
        # 绑定联动事件：切换企业刷新组长、切换角色控制字段显示
        self.role_box.currentIndexChanged.connect(self.toggle_role_fields)
        btn = QPushButton("完成注册")
        btn.setObjectName("PrimaryButton")
        btn.setMinimumHeight(42)
        btn.clicked.connect(self.reg)
        card_layout.addLayout(form)
        card_layout.addSpacing(8)
        card_layout.addWidget(btn)
        layout.addWidget(card)
        self.refresh_leader_options()
        self.load_depts()
        self.toggle_role_fields()

    def get_departments(self):
        with get_db() as conn:
            cursor = conn.cursor(pymysql.cursors.DictCursor)
            cursor.execute("SELECT dept_id, dept_name FROM Department")
            return cursor.fetchall()

    def load_depts(self):
        depts = self.get_departments()
        self.dept_box.clear()
        for d in depts:
            self.dept_box.addItem(d["dept_name"], d["dept_id"])
        if self.dept_box.count() > 0:
            self.dept_box.setCurrentIndex(0)
        else:
            self.dept_box.setCurrentIndex(-1)
    def refresh_leader_options(self):
        # 切换企业刷新同企业组长列表
        self.leader_box.clear()
        target_eid = self.e_list[0]["e_id"]
        leader_list = get_leader_by_eid(target_eid)
        if not leader_list:
            self.leader_box.addItem("当前企业暂无组长，请联系管理员", None)
            self.leader_box.setEnabled(False)
        else:
            self.leader_box.setEnabled(True)
            for leader in leader_list:
                self.leader_box.addItem(leader['u_name'], leader["u_id"])

    def toggle_role_fields(self):
        role_text = self.role_box.currentData()
        if role_text == "employee":
            self.leader_label.setVisible(True)
            self.leader_box.setVisible(True)
            self.dept_label.setVisible(False)
            self.dept_box.setVisible(False)
            self.dept_box.setCurrentIndex(0)
            self.leader_box.setEnabled(True)
        elif role_text == "leader":
            self.leader_label.setVisible(False)
            self.leader_box.setVisible(False)
            self.dept_label.setVisible(True)
            self.dept_box.setVisible(True)
            self.leader_box.setCurrentIndex(0)
            if self.dept_box.count() > 0:
                self.dept_box.setCurrentIndex(0)
        else:
            self.leader_label.setVisible(False)
            self.leader_box.setVisible(False)
            self.dept_label.setVisible(False)
            self.dept_box.setVisible(False)
            self.leader_box.setCurrentIndex(0)
            self.dept_box.setCurrentIndex(0)
    def reg(self):
        name = self.name_edit.text().strip()
        acc = self.acc_edit.text().strip()
        pwd = self.pwd_edit.text().strip()
        phone = self.phone_edit.text().strip()

        if not all([name, acc, pwd, phone]):
            QMessageBox.warning(self, "提示", "表单必填项不允许为空")
            return

        role = self.role_box.currentData()

        eid = self.e_list[0]["e_id"]
        dept_id = self.dept_box.currentData()
        if not all([name, acc, pwd]):
            QMessageBox.warning(self, "提示", "姓名、账号、密码不能为空")
            return
        if len(pwd) < 6:
            QMessageBox.warning(self, "提示", "密码不少于6位")
            return

        leader_uid = None

        if role == "employee":
            leader_uid = self.leader_box.currentData()
            if leader_uid is None:
                QMessageBox.warning(self, "校验失败", "员工必须选择直属组长")
                return
        elif role == "leader":
            dept_id = self.dept_box.currentData()
            if dept_id is None:
                QMessageBox.warning(self, "校验失败", "组长必须选择所属部门")
                return
        # 其他角色不传 leader_uid 和 dept_id
        res = user_register(name, acc, pwd, role, eid, phone, leader_uid, dept_id)
        # 区分注册返回码弹窗
        if res == -1:
            QMessageBox.warning(self, "校验失败", "普通员工必须选择直属组长")
        elif res == -2:
            QMessageBox.warning(self, "校验失败", "所选组长不属于当前企业")
        elif res == -3:
            QMessageBox.warning(self, "校验失败", "组长/管理员无需绑定直属组长")
        elif res is None:
            QMessageBox.warning(self, "失败", "账号重复或不存在，请更换")
        elif isinstance(res, int) and res > 0:
            QMessageBox.information(self, "成功", "注册完成，返回登录")
            self.accept()
        else:
            QMessageBox.warning(self, "失败", "账号重复，请更换")
def create_test_users(target_total=10, num_applications=10):
    """生成测试用户（含各类角色），并为每个用户生成10个随机状态的报销申请"""
    import random
    try:
        with get_db() as conn:
            pass
    except pymysql.err.OperationalError as e:
        if e.args[0] == 1049:  # Unknown database 'bill_db'
            init_db()
            print("数据库已重新初始化，继续生成测试数据...")
        else:
            raise

    conn = get_db()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    conn = get_db()
    cursor = conn.cursor(pymysql.cursors.DictCursor)

    # 检查当前用户数
    cursor.execute("SELECT COUNT(*) AS cnt FROM User")
    current_count = cursor.fetchone()["cnt"]
    if current_count >= target_total:
        conn.close()
        return f"当前已有 {current_count} 个用户，已达到目标 {target_total}，无需创建。"

    needed = target_total - current_count
    enterprises = []
    cursor.execute("SELECT e_id, e_name FROM Enterprise ORDER BY e_id")
    enterprises = cursor.fetchall()
    if not enterprises:
        conn.close()
        return "错误：没有企业数据，请先初始化数据库。"

    # 获取部门列表（单企业，直接取所有部门）
    cursor.execute("SELECT dept_id FROM Department")
    depts = [row["dept_id"] for row in cursor.fetchall()]
    if not depts:
        conn.close()
        return "错误：没有部门数据，请先初始化数据库。"

    # 预设随机数据
    place_names = ["XX酒楼", "商务酒店", "星巴克", "肯德基", "沃尔玛", "京东", "淘宝", "滴滴出行", "美团", "携程"]
    bill_name_templates = ["午餐", "晚餐", "差旅费", "办公用品", "会议费", "招待费", "交通费", "通讯费", "培训费", "维修费"]
    statuses = ['draft', 'pending_first', 'pending_second', 'approved', 'rejected', 'cancelled']

    created = 0

    eid = enterprises[0]["e_id"]

    leader_count = min(2, needed // 3) if needed > 3 else 0
    manager_count = 1 if needed > 2 else 0
    finance_count = 1 if needed > 1 else 0
    employee_count = needed - leader_count - manager_count - finance_count

    # 生成组长
    leader_ids = []
    # 生成组长
    for i in range(leader_count):
        u_name = f"组长_{i + 1}"
        u_acc = f"leader_{eid}_{i + 1}"
        phone = f"1380000{100 + i}"
        dept_id = random.choice(depts)
        try:
            cursor.execute(
                "INSERT INTO User (u_name, u_acc, u_pwd, u_role, e_id, u_phone, leader_uid, dept_id) "
                "VALUES (%s, %s, %s, 'leader', %s, %s, NULL, %s)",
                (u_name, u_acc, hash_password("123456"), eid, phone, dept_id)
            )
            conn.commit()
            uid = cursor.lastrowid
            leader_ids.append(uid)
            created += 1
            # 不生成申请
        except pymysql.IntegrityError:
            conn.rollback()
            continue

    # 生成主管
    if manager_count > 0:
        u_name = "主管_1"
        u_acc = f"manager_{eid}_1"
        phone = "1380001" + str(100 + eid)
        dept_id = random.choice(depts)
        try:
            cursor.execute(
                "INSERT INTO User (u_name, u_acc, u_pwd, u_role, e_id, u_phone, leader_uid, dept_id) "
                "VALUES (%s, %s, %s, 'manager', %s, %s, NULL, %s)",
                (u_name, u_acc, hash_password("123456"), eid, phone, dept_id)
            )
            conn.commit()
            uid = cursor.lastrowid
            created += 1
            # 不生成申请
        except pymysql.IntegrityError:
            conn.rollback()

    # 生成财务
    if finance_count > 0:
        u_name = "财务_1"
        u_acc = f"finance_{eid}_1"
        phone = "1380002" + str(100 + eid)
        dept_id = random.choice(depts)
        try:
            cursor.execute(
                "INSERT INTO User (u_name, u_acc, u_pwd, u_role, e_id, u_phone, leader_uid, dept_id) "
                "VALUES (%s, %s, %s, 'finance', %s, %s, NULL, %s)",
                (u_name, u_acc, hash_password("123456"), eid, phone, dept_id)
            )
            conn.commit()
            uid = cursor.lastrowid
            created += 1
            # 不生成申请
        except pymysql.IntegrityError:
            conn.rollback()

    # 生成员工
    for i in range(employee_count):
        if leader_ids:
            leader_uid = random.choice(leader_ids)
        else:
            # 没有组长则跳过
            continue
        u_name = f"员工_{i+1}"
        u_acc = f"emp_{eid}_{i+1:03d}"
        phone = f"1380003{100 + i}"
        try:
            # 获取组长部门
            cursor.execute("SELECT dept_id FROM User WHERE u_id = %s", (leader_uid,))
            leader_dept = cursor.fetchone()
            dept_id = leader_dept["dept_id"] if leader_dept else None
            cursor.execute(
                "INSERT INTO User (u_name, u_acc, u_pwd, u_role, e_id, u_phone, leader_uid, dept_id) "
                "VALUES (%s, %s, %s, 'employee', %s, %s, %s, %s)",
                (u_name, u_acc, hash_password("123456"), eid, phone, leader_uid, dept_id)
            )
            conn.commit()
            uid = cursor.lastrowid
            created += 1
            create_random_applications(cursor, uid, conn, place_names, bill_name_templates, statuses, depts, num_applications)
        except pymysql.IntegrityError:
            conn.rollback()
            if leader_ids:
                leader_ids.remove(leader_uid) if len(leader_ids) > 1 else None
            continue

    conn.close()
    return f"创建成功！共创建 {created} 个新用户，当前总用户数：{current_count + created}，每个用户已生成100条随机报销申请。"


def create_random_applications(cursor, user_id, conn, place_names, bill_name_templates, statuses, depts, num_applications=10):
    """为指定用户生成指定条随机报销申请"""
    from datetime import datetime, timedelta
    import random

    # 随机生成过去一年的日期时间
    end_date = datetime.now()
    start_date = end_date - timedelta(days=365)

    for _ in range(100):
        # 随机选择状态
        status = random.choice(statuses)
        # 随机金额 10~5000
        amount = round(random.uniform(10, 5000), 2)
        # 随机时间
        bl_time = start_date + timedelta(seconds=random.randint(0, int((end_date - start_date).total_seconds())))
        bl_time_str = bl_time.strftime("%Y-%m-%d %H:%M:%S")
        # 随机账单类型
        bl_type = random.choice(list(BL_TYPE_NAMES.keys()))
        # 随机消费门店
        pl_name = random.choice(place_names)
        # 随机支付方式
        py_name = random.choice(PAYMENT_METHODS)
        # 随机消费目的
        ctg_name = random.choice(CONSUMPTION_PURPOSES)
        # 随机账单名称
        bl_name = random.choice(bill_name_templates)
        # 备注
        bl_rmk = f"随机生成备注_{random.randint(1,100)}"

        # 插入申请
        cursor.execute('''
            INSERT INTO Application (
                bl_name, ap_amt, ap_time, u_prop, u_recv,
                first_audit_uid, second_audit_uid, ap_audit_step,
                bl_type, pl_name, py_name, bl_time, bl_rmk, ctg_name
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
            )
        ''', (
            bl_name, amount, datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            user_id, user_id,  # u_prop 和 u_recv 均为本人
            None, None,  # first_audit_uid, second_audit_uid
            status,
            bl_type, pl_name, py_name, bl_time_str, bl_rmk, ctg_name
        ))
    conn.commit()
def update_password_by_phone(phone: str, new_password: str) -> bool:
    """根据手机号更新密码，成功返回 True，失败返回 False"""
    try:
        hashed = hash_password(new_password)
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE User SET u_pwd = %s WHERE u_phone = %s", (hashed, phone))
            conn.commit()
            return cursor.rowcount > 0
    except Exception:
        return False

def generate_verification_code(length=6) -> str:
    """生成指定长度的数字验证码"""
    import random
    return ''.join(random.choices('0123456789', k=length))
# ===================== 登录窗口 =====================
class LoginDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.user = None
        self.setWindowTitle("账单系统登录")
        self.setObjectName("LoginDialog")
        self.setWindowFlags(Qt.Window | Qt.WindowMinimizeButtonHint | Qt.WindowMaximizeButtonHint | Qt.WindowCloseButtonHint)
        self.setWindowState(Qt.WindowMaximized)
        self.resize(1200, 760)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        body = QFrame()
        body.setObjectName("LoginBody")
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(0)
        body_layout.addStretch(1)

        card = QFrame()
        card.setObjectName("LoginFormCard")
        card.setFixedWidth(540)
        add_shadow(card, blur=34, y=12, color=(18, 31, 53, 42))
        form_layout_wrap = QVBoxLayout(card)
        form_layout_wrap.setContentsMargins(54, 48, 54, 44)
        form_layout_wrap.setSpacing(18)

        title = QLabel("欢迎登录")
        title.setObjectName("LoginMainTitle")
        subtitle = QLabel("账单管理系统")
        subtitle.setObjectName("LoginMainSub")
        title.setAlignment(Qt.AlignCenter)
        subtitle.setAlignment(Qt.AlignCenter)
        form_layout_wrap.addWidget(title)
        form_layout_wrap.addWidget(subtitle)

        form_layout_wrap.addSpacing(18)

        self.acc = QLineEdit()
        self.acc.setPlaceholderText("请输入账号")
        self.pwd = QLineEdit()
        self.pwd.setEchoMode(QLineEdit.Password)
        self.pwd.setPlaceholderText("请输入密码")
        btn_login = QPushButton("登录")
        btn_reg = QPushButton("新用户注册")
        btn_login.setObjectName("PrimaryButton")
        btn_reg.setObjectName("SecondaryButton")
        btn_login.setMinimumHeight(42)
        btn_reg.setMinimumHeight(42)
        btn_login.clicked.connect(self.do_login)
        btn_reg.clicked.connect(self.open_reg)
        self.pwd.returnPressed.connect(self.do_login)

        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignLeft)
        form.setVerticalSpacing(14)
        form.addRow("登录账号", self.acc)
        form.addRow("登录密码", self.pwd)

        hint = QLabel("首次使用请先注册账号，注册后返回此处登录。")
        hint.setObjectName("MutedText")
        hint.setAlignment(Qt.AlignCenter)

        # 表单、登录、注册按钮先添加
        form_layout_wrap.addLayout(form)
        form_layout_wrap.addWidget(btn_login)
        form_layout_wrap.addWidget(btn_reg)
        bottom_btn_layout = QHBoxLayout()
        bottom_btn_layout.setSpacing(8)
        btn_forgot = QPushButton("忘记密码？")
        btn_forgot.setObjectName("GhostButton")
        btn_forgot.setMinimumHeight(36)
        btn_forgot.clicked.connect(self.open_forgot_password)
        bottom_btn_layout.addWidget(btn_forgot)

        btn_clear_db = QPushButton("清空数据库")
        btn_clear_db.setObjectName("RejectButton")  # 红色警示样式
        btn_clear_db.setMinimumHeight(36)
        btn_clear_db.clicked.connect(self.clear_test_database)
        bottom_btn_layout.addWidget(btn_clear_db)

        bottom_btn_layout.addStretch()
        form_layout_wrap.addLayout(bottom_btn_layout)

        # 间距+提示文字
        form_layout_wrap.addSpacing(6)
        form_layout_wrap.addWidget(hint)
        self.count_spin = QSpinBox()
        self.count_spin.setRange(1, 500)
        self.count_spin.setValue(10)
        # 自定义生成测试数据
        gen_layout = QHBoxLayout()
        gen_layout.setSpacing(8)

        gen_layout.addWidget(QLabel("用户数量:"))
        self.user_count_spin = QSpinBox()
        self.user_count_spin.setRange(1, 500)
        self.user_count_spin.setValue(10)
        gen_layout.addWidget(self.user_count_spin)

        gen_layout.addWidget(QLabel("每用户账单数:"))
        self.app_count_spin = QSpinBox()
        self.app_count_spin.setRange(0, 500)  # 允许0表示无账单
        self.app_count_spin.setValue(10)
        gen_layout.addWidget(self.app_count_spin)

        btn_test_data = QPushButton("生成测试用户")
        btn_test_data.setObjectName("SecondaryButton")
        btn_test_data.setMinimumHeight(36)
        # 点击时传入两个SpinBox的值
        btn_test_data.clicked.connect(
            lambda: self.create_test_users(
                self.user_count_spin.value(),
                self.app_count_spin.value()
            )
        )
        gen_layout.addWidget(btn_test_data)
        gen_layout.addStretch()
        form_layout_wrap.addLayout(gen_layout)
        body_layout.addWidget(card, 0, Qt.AlignCenter)
        body_layout.addStretch(1)

        layout.addWidget(body)

    # ===================== 用户密码重置 =====================

    def clear_test_database(self):
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("高危二次确认")
        msg_box.setText("执行操作会销毁库内全部表、业务数据，仅开发调试可使用，确定继续吗？")
        msg_box.setIcon(QMessageBox.Question)

        palette = QPalette()
        palette.setColor(QPalette.Window, QColor("#e9f2fb"))
        palette.setColor(QPalette.WindowText, QColor("#d62828"))
        palette.setColor(QPalette.Button, QColor("#2563eb"))
        palette.setColor(QPalette.ButtonText, QColor("#ffffff"))
        palette.setColor(QPalette.Text, QColor("#d62828"))
        msg_box.setPalette(palette)
        msg_font = QFont("Microsoft YaHei", 16)
        msg_box.setFont(msg_font)
        btn_yes = msg_box.addButton("Yes", QMessageBox.YesRole)
        btn_no = msg_box.addButton("No", QMessageBox.NoRole)
        msg_box.exec()
        if msg_box.clickedButton() != btn_yes:
            return
        try:
            # 1. 先杀掉目标库所有会话，解除锁占用
            conn = pymysql.connect(
                host=DB_CONFIG["host"],
                user=DB_CONFIG["user"],
                password=DB_CONFIG["password"],
                charset=DB_CONFIG["charset"]
            )
            cursor = conn.cursor(pymysql.cursors.DictCursor)
            # 查询所有连接到目标库的进程并kill
            cursor.execute(f"SELECT ID FROM INFORMATION_SCHEMA.PROCESSLIST WHERE DB='{DB_CONFIG['database']}'")
            process_list = cursor.fetchall()
            for proc in process_list:
                cursor.execute(f"KILL {proc['ID']};")

            # 2. 删库
            cursor.execute("SET FOREIGN_KEY_CHECKS = 0;")
            cursor.execute(f"DROP DATABASE IF EXISTS {DB_CONFIG['database']};")
            cursor.execute("SET FOREIGN_KEY_CHECKS = 1;")
            conn.commit()
            conn.close()

            # 3. 短暂延时释放锁，再重建库表
            import time
            time.sleep(0.3)
            init_db()

            success_box = QMessageBox(self)
            success_box.setWindowTitle("执行完成")
            success_box.setText("数据库已彻底清空并重建，所有旧数据已删除")
            success_box.setIcon(QMessageBox.Information)
            success_box.setPalette(palette)
            success_box.exec()
        except Exception as e:
            err_box = QMessageBox(self)
            err_box.setWindowTitle("操作失败")
            err_box.setText(f"数据库重置异常：{str(e)}")
            err_box.setIcon(QMessageBox.Critical)
            err_box.setPalette(palette)
            err_box.exec()

    def create_test_users(self, user_count, app_count):
        """生成测试用户"""
        try:
            msg = create_test_users(user_count, app_count)
            QMessageBox.information(self, "生成结果", msg)
        except Exception as e:
            QMessageBox.critical(self, "错误", f"生成测试用户失败：{str(e)}")

    def open_reg(self):
        e_data = get_E()
        RegisterDialog(e_data).exec()

    def toggle_window_size(self):
        if self.isMaximized():
            self.restore_normal_window()
            self.max_btn.setText("□")
        else:
            self.showMaximized()
            self.max_btn.setText("❐")

    def restore_normal_window(self):
        self.showNormal()
        self.resize(*self.normal_size)
        screen = QApplication.primaryScreen().availableGeometry()
        self.move(
            screen.x() + (screen.width() - self.width()) // 2,
            screen.y() + (screen.height() - self.height()) // 2
        )

    def title_mouse_press(self, event):
        if event.button() == Qt.LeftButton:
            if self.isMaximized():
                self.restore_normal_window()
                self.max_btn.setText("□")
                self.move(event.globalPosition().toPoint().x() - self.width() // 2, self.y())
            self.dragging = True
            self.drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def title_mouse_move(self, event):
        if self.dragging and event.buttons() & Qt.LeftButton:
            self.move(event.globalPosition().toPoint() - self.drag_offset)
            event.accept()

    def title_mouse_release(self, event):
        self.dragging = False
        event.accept()

    def open_forgot_password(self):
        dlg = ForgotPasswordDialog()
        dlg.exec()
    def do_login(self):
        acc = self.acc.text().strip()
        pwd = self.pwd.text().strip()
        user = user_login(acc, pwd)
        if user:
            self.user = user
            self.accept()
        else:
            QMessageBox.warning(self, "错误", "账号或密码错误")
# ===================== 忘记密码窗口 =====================
class ForgotPasswordDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("重置密码")
        self.setObjectName("ForgotPasswordDialog")
        self.setModal(True)
        self.resize(400, 280)
        self.code = ""  # 存储当前验证码
        self.setStyleSheet("""
                    QDialog#ForgotPasswordDialog {
                        background-color: #ffffff;
                    }
                    QLabel {
                        color: #000000;
                        font-size: 14px;
                    }
                    QLineEdit {
                        background-color: #ffffff;
                        color: #000000;
                        border: 1px solid #d0d0d0;
                        border-radius: 6px;
                        padding: 6px;
                    }
                    QPushButton {
                        background-color: #2563eb;
                        color: #ffffff;
                        border: none;
                        border-radius: 6px;
                        padding: 8px 16px;
                        font-weight: bold;
                    }
                    QPushButton#GhostButton {
                        background-color: #f8fafc;
                        color: #475569;
                        border: 1px solid #dbe5ef;
                    }
                    QPushButton#GhostButton:hover {
                        background-color: #e5e9f0;
                    }
                    QPushButton#PrimaryButton {
                        background-color: #2563eb;
                        color: #ffffff;
                    }
                    QPushButton#PrimaryButton:hover {
                        background-color: #1d4ed8;
                    }
                    QPushButton#SecondaryButton {
                        background-color: #eef4fb;
                        color: #1f3b68;
                    }
                    QPushButton#SecondaryButton:hover {
                        background-color: #dbe7f6;
                    }
                    QFormLayout {
                        color: #000000;
                    }
                    QHBoxLayout, QVBoxLayout {
                        color: #000000;
                    }
                """)
        layout = QVBoxLayout(self)
        layout.setSpacing(14)

        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignLeft)
        form.setVerticalSpacing(10)

        self.phone_edit = QLineEdit()
        self.phone_edit.setPlaceholderText("请输入注册时绑定的手机号")
        self.code_edit = QLineEdit()
        self.code_edit.setPlaceholderText("请输入验证码")
        self.code_edit.setMaxLength(6)

        # 获取验证码按钮
        self.get_code_btn = QPushButton("获取验证码")
        self.get_code_btn.setObjectName("GhostButton")
        self.get_code_btn.setFixedWidth(100)
        self.get_code_btn.clicked.connect(self.send_code)

        # 密码框
        self.new_pwd_edit = QLineEdit()
        self.new_pwd_edit.setEchoMode(QLineEdit.Password)
        self.new_pwd_edit.setPlaceholderText("新密码（至少6位）")
        self.confirm_pwd_edit = QLineEdit()
        self.confirm_pwd_edit.setEchoMode(QLineEdit.Password)
        self.confirm_pwd_edit.setPlaceholderText("再次输入新密码")

        form.addRow("手机号", self.phone_edit)
        # 验证码行：输入框 + 按钮
        code_row = QHBoxLayout()
        code_row.addWidget(self.code_edit)
        code_row.addWidget(self.get_code_btn)
        form.addRow("验证码", code_row)
        form.addRow("新密码", self.new_pwd_edit)
        form.addRow("确认密码", self.confirm_pwd_edit)

        layout.addLayout(form)

        # 按钮
        btn_box = QHBoxLayout()
        confirm_btn = QPushButton("确认修改")
        confirm_btn.setObjectName("PrimaryButton")
        confirm_btn.clicked.connect(self.reset_password)
        cancel_btn = QPushButton("取消")
        cancel_btn.setObjectName("SecondaryButton")
        cancel_btn.clicked.connect(self.reject)

        btn_box.addWidget(confirm_btn)
        btn_box.addWidget(cancel_btn)
        layout.addLayout(btn_box)

        # 简单倒计时（仅用于演示禁用按钮，实际可加QTimer）
        self.timer = None
        self.countdown = 0

    def send_code(self):
        """生成验证码并模拟发送（实际应发短信）"""
        phone = self.phone_edit.text().strip()
        if not phone:
            QMessageBox.warning(self, "提示", "请先输入手机号")
            return
        # 检查手机号是否存在
        with get_db() as conn:
            cursor = conn.cursor(pymysql.cursors.DictCursor)
            cursor.execute("SELECT u_id FROM User WHERE u_phone = %s", (phone,))
            if not cursor.fetchone():
                QMessageBox.warning(self, "提示", "该手机号未注册，请核对")
                return

        # 生成验证码
        self.code = generate_verification_code()
        # 演示：弹窗显示验证码（实际应发送短信）
        QMessageBox.information(self, "验证码", f"您的验证码是：{self.code}\n（演示功能，实际将发送短信）")
        # 可在此加入倒计时逻辑，此处省略
    def reset_password(self):
        phone = self.phone_edit.text().strip()
        code_input = self.code_edit.text().strip()
        new_pwd = self.new_pwd_edit.text()
        confirm_pwd = self.confirm_pwd_edit.text()

        # 校验
        if not phone:
            QMessageBox.warning(self, "提示", "请输入手机号")
            return
        if not code_input:
            QMessageBox.warning(self, "提示", "请输入验证码")
            return
        if code_input != self.code:
            QMessageBox.warning(self, "错误", "验证码不正确，请重新获取")
            return
        if len(new_pwd) < 6:
            QMessageBox.warning(self, "提示", "新密码长度至少6位")
            return
        if new_pwd != confirm_pwd:
            QMessageBox.warning(self, "提示", "两次输入的密码不一致")
            return

        # 更新密码
        if update_password_by_phone(phone, new_pwd):
            QMessageBox.information(self, "成功", "密码已重置，请使用新密码登录")
            self.accept()
        else:
            QMessageBox.critical(self, "错误", "密码重置失败，请稍后重试")
# ===================== 主窗口 =====================


class BillMainWin(QMainWindow):
    def __init__(self, user):
        super().__init__()
        self.user = user
        self.role = user["u_role"]
        self.e_id = user["e_id"]
        self.AMOUNT_THRESHOLD = 1000.00
        self._secret_revealed = False
        self._secret_total_value = 0.0
        self._budget_secret_revealed = False
        self._budget_remain_value = 0.0
        self._budget_warn_value = 0.0
        self.setWindowTitle(f"账单管理系统 | {anonymize_name(user['u_name'])}")
        self.resize(1250, 820)
        self.stat_bill_count = QLabel("0")
        self.stat_total_amount = QLabel("¥ 0.00")
        self.stat_latest_date = QLabel("-")
        self.total_auth_btn = QPushButton("验证查看")
        self.home_status_label = QLabel("数据加载中...")
        self.home_recent_label = QLabel("暂无账单")
        self._ui_initialized = False
        self.current_draft_id = None
        self.selected_apply_files = []
        self.enterprise_phone = ""
        try:
            with get_db() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT e_phone FROM Enterprise LIMIT 1")
                row = cursor.fetchone()
                if row and row[0]:
                    self.enterprise_phone = row[0]
        except Exception:
            pass
        # 财务经理先创建部门下拉框
        if self.role == "finance":
            self.dept_combo = QComboBox()
            self.dept_combo.setMinimumWidth(150)
            self.dept_combo.currentIndexChanged.connect(self.on_dept_changed)
            self.load_departments()

        # 构建界面
        self.init_ui()

        # 加载基础数据
        self.load_base_data()
        if self.role == "leader":
            self.load_employees()
        if self.role in ("leader", "manager", "finance"):
            self.load_audit_employees()
        self.backup_dir = os.path.join(os.getcwd(), "backup")
        os.makedirs(self.backup_dir, exist_ok=True)
        self.attachments_dir = os.path.join(os.getcwd(), "attachments")
        os.makedirs(self.attachments_dir, exist_ok=True)
        if self.role == "finance":
            self.auto_backup_timer = QTimer()
            self.auto_backup_timer.timeout.connect(self.auto_backup)
            self.auto_backup_timer.start(24 * 60 * 60 * 1000)
        else:
            self.auto_backup_timer = None
        self.refresh_data()

    def on_dept_changed(self):
        # 刷新统计和账单数据
        self.refresh_data()
        # 如果资金管理页面当前可见，则刷新资金列表
        if hasattr(self, 'fund_page') and self.fund_page.isVisible():
            self.load_fund_data()

    def verify_and_show_budget(self):
        """验证身份后显示预算剩余和预警阈值（仅财务经理）"""
        from PySide6.QtWidgets import QDialog, QFormLayout, QLineEdit, QDialogButtonBox, QVBoxLayout, QMessageBox

        dialog = QDialog(self)
        dialog.setWindowTitle("身份验证")
        dialog.setModal(True)
        dialog.setStyleSheet("""
               QDialog {
                   background: #ffffff;
               }
               QLabel {
                   color: #000000;
                   font-size: 14px;
               }
               QLineEdit {
                   background: #ffffff;
                   color: #000000;
                   border: 1px solid #d0d0d0;
                   border-radius: 6px;
                   padding: 6px;
               }
               QPushButton {
                   background-color: #2563eb;
                   color: #ffffff;
                   border: none;
                   border-radius: 6px;
                   padding: 8px 16px;
                   font-weight: bold;
               }
               QPushButton:hover {
                   background-color: #1d4ed8;
               }
               QDialogButtonBox QPushButton[text="Cancel"] {
                   background-color: #eef4fb;
                   color: #1f3b68;
               }
               QDialogButtonBox QPushButton[text="Cancel"]:hover {
                   background-color: #dbe7f6;
               }
           """)
        layout = QVBoxLayout(dialog)

        form = QFormLayout()
        name_edit = QLineEdit()
        name_edit.setPlaceholderText("请输入您的姓名")
        pwd_edit = QLineEdit()
        pwd_edit.setEchoMode(QLineEdit.Password)
        pwd_edit.setPlaceholderText("请输入登录密码")
        form.addRow("姓名", name_edit)
        form.addRow("密码", pwd_edit)
        layout.addLayout(form)

        btn_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btn_box.accepted.connect(dialog.accept)
        btn_box.rejected.connect(dialog.reject)
        layout.addWidget(btn_box)

        if dialog.exec() == QDialog.Accepted:
            name = name_edit.text().strip()
            pwd = pwd_edit.text().strip()
            if name == self.user["u_name"] and verify_password(pwd, self.user["u_pwd"]):
                self._budget_secret_revealed = True
                self.refresh_data()  # 刷新显示
                QMessageBox.information(self, "验证通过", "预算信息已显示")
            else:
                QMessageBox.warning(self, "验证失败", "姓名或密码错误，请重试")
    def get_total_balance(self):
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT SUM(balance) FROM User WHERE u_role IN ('employee','leader','manager')")
            row = cursor.fetchone()
            return float(row[0] or 0)
    def load_departments(self):
        self.dept_combo.clear()
        with get_db() as conn:
            cursor = conn.cursor(pymysql.cursors.DictCursor)
            cursor.execute("SELECT dept_id, dept_name FROM Department")
            depts = cursor.fetchall()
            for d in depts:
                self.dept_combo.addItem(d["dept_name"], d["dept_id"])
            if self.dept_combo.count() > 0:
                self.dept_combo.setCurrentIndex(0)
    def apply_filter(self):
        self.refresh_data()

    def reset_filter(self):
        self.filter_bl_type.setCurrentIndex(0)
        self.filter_ctg.setCurrentIndex(0)
        self.filter_py.setCurrentIndex(0)
        self.filter_status.setCurrentIndex(0)
        self.filter_bill_name.clear()
        self.filter_date_start.setDate(QDate(2000, 1, 1))
        self.filter_date_end.setDate(QDate.currentDate())
        self.filter_amount_min.setValue(0)
        self.filter_amount_max.setValue(0)
        if self.role == "leader" and hasattr(self, 'employee_combo'):
            if self.employee_combo.count() > 0:
                self.employee_combo.setCurrentIndex(0)
        self.refresh_data()

    def _filter_ap_list(self, ap_list):
        bl_type = self.filter_bl_type.currentData()
        ctg = self.filter_ctg.currentData()
        py = self.filter_py.currentData()
        status = self.filter_status.currentData()
        bill_name_keyword = self.filter_bill_name.text().strip()
        date_start = self.filter_date_start.date().toString("yyyy-MM-dd")
        date_end = self.filter_date_end.date().toString("yyyy-MM-dd")
        amount_min = self.filter_amount_min.value()
        amount_max = self.filter_amount_max.value()

        filtered = []
        for item in ap_list:
            # 账单类型
            if bl_type and item.get("bl_type") != bl_type:
                continue
            # 消费目的
            if ctg and item.get("ctg_name") != ctg:
                continue
            # 支付方式
            if py and item.get("py_name") != py:
                continue
            # 单据状态
            if status and item.get("ap_audit_step") != status:
                continue
            # 账单名称（模糊匹配）
            if bill_name_keyword:
                bl_name = item.get("bl_name", "")
                if bill_name_keyword.lower() not in bl_name.lower():
                    continue
            # 日期范围
            bl_date_str = str(item.get("bl_time", ""))[:10]
            if bl_date_str and (bl_date_str < date_start or bl_date_str > date_end):
                continue
            # 金额范围
            amount = float(item.get("ap_amt", 0))
            if amount_min > 0 and amount < amount_min:
                continue
            if amount_max > 0 and amount > amount_max:
                continue
            filtered.append(item)
        return filtered


    def refresh_data(self):
        if not self._ui_initialized:
            return
        # 1. 获取报销申请列表
        if self.role == "employee":
            ap_list_all = query_user_AP(self.user["u_id"])
        elif self.role == "leader":
            selected_uid = self.employee_combo.currentData() if hasattr(self, 'employee_combo') else None
            if selected_uid is None:
                # 下拉框被禁用（无员工）或未初始化，返回空列表
                ap_list_all = []
            elif selected_uid == -1:
                # 选择“全部”：查询该组长所有下属的报销申请
                with get_db() as conn:
                    cursor = conn.cursor(pymysql.cursors.DictCursor)
                    # 获取该组长所有下属的 u_id
                    cursor.execute("""
                            SELECT u_id FROM User
                            WHERE e_id = %s AND leader_uid = %s
                        """, (self.e_id, self.user["u_id"]))
                    subordinate_ids = [row["u_id"] for row in cursor.fetchall()]
                    if not subordinate_ids:
                        ap_list_all = []
                    else:
                        # 构建 IN 查询，动态生成占位符
                        placeholders = ", ".join(["%s"] * len(subordinate_ids))
                        query = f"""
                                SELECT ap.*, u.u_name AS prop_name
                                FROM Application ap
                                LEFT JOIN User u ON ap.u_prop = u.u_id
                                WHERE ap.u_prop IN ({placeholders})
                                ORDER BY ap.ap_time DESC
                            """
                        cursor.execute(query, subordinate_ids)
                        ap_list_all = cursor.fetchall()
            else:
                # 选择具体员工
                ap_list_all = query_user_AP(selected_uid)
        elif self.role == "finance":
            dept_id = self.dept_combo.currentData() if hasattr(self, 'dept_combo') else None
            with get_db() as conn:
                cursor = conn.cursor(pymysql.cursors.DictCursor)
                sql = """
                        SELECT ap.*, u.u_name AS prop_name
                        FROM Application ap
                        LEFT JOIN User u ON ap.u_prop = u.u_id
                        WHERE u.e_id = %s
                    """
                params = [self.e_id]
                if dept_id is not None:
                    sql += " AND u.dept_id = %s"
                    params.append(dept_id)
                sql += " ORDER BY ap.ap_time DESC"
                cursor.execute(sql, params)
                ap_list_all = cursor.fetchall()
        else:
            ap_list_all = []
        # 统一计算总金额（全部数据）
        total_amount = sum(float(item["ap_amt"] or 0) for item in ap_list_all)

        # 2. 更新统计卡片
        if self.role == "finance":
            dept_id = self.dept_combo.currentData() if hasattr(self, 'dept_combo') else None
            if dept_id is not None:
                bud = get_BUD_by_dept_id(dept_id)
                if bud:
                    self._budget_remain_value = float(bud['bud_remain'])
                    self._budget_warn_value = float(bud['bud_warn'])
                else:
                    self._budget_remain_value = 0.0
                    self._budget_warn_value = 0.0
            else:
                self._budget_remain_value = 0.0
                self._budget_warn_value = 0.0

            # 根据验证状态显示数值或掩码
            if self._budget_secret_revealed:
                self.stat_total_amount.setText(f"¥ {self._budget_remain_value:.2f}")
                self.stat_total_amount.setVisible(True)
                self.budget_remain_btn.setVisible(False)
                self.stat_latest_date.setText(f"¥ {self._budget_warn_value:.2f}")
                self.stat_latest_date.setVisible(True)
                self.budget_warn_btn.setVisible(False)
            else:
                self.stat_total_amount.setVisible(False)
                self.budget_remain_btn.setVisible(True)
                self.stat_latest_date.setVisible(False)
                self.budget_warn_btn.setVisible(True)

            self.stat_bill_count.setText(str(len(ap_list_all)))
        else:
            # 非财务角色：根据验证状态显示用户余额
            balance = get_user_balance(self.user['u_id'])
            self._secret_total_value = balance
            self.stat_bill_count.setText(str(len(ap_list_all)))
            if ap_list_all:
                latest = max(item["bl_time"] for item in ap_list_all)
                self.stat_latest_date.setText(str(latest)[:10])
            else:
                self.stat_latest_date.setText("-")

            # 控制余额显示（验证通过后显示）
            if self._secret_revealed:
                self.stat_total_amount.setText(f"¥ {balance:.2f}")
                self.stat_total_amount.setVisible(True)
                self.total_auth_btn.setVisible(False)
            else:
                self.stat_total_amount.setVisible(False)
                self.total_auth_btn.setVisible(True)

        # 3. 更新首页概览
        self.home_status_label.setText(f"共 {len(ap_list_all)} 条账单记录")  # 修改4
        if ap_list_all:
            latest = max(item["bl_time"] for item in ap_list_all)
            self.home_recent_label.setText(f"最近账单：{latest}")
        else:
            self.home_recent_label.setText("暂无账单")

        # 4. 更新“账单明细”表格
        if self.role in ("employee", "leader"):
            ap_list_display = self._filter_ap_list(ap_list_all)
            self.bill_page_apply_table.setRowCount(len(ap_list_display))
            for r, ap in enumerate(ap_list_display):
                stat_text = APPLY_STATE_NAMES[ap["ap_audit_step"]]
                cells = [
                    str(ap["ap_id"]),
                    ap.get("bl_name", ""),
                    self.format_money(ap["ap_amt"]),
                    stat_text,
                    self.format_datetime(ap.get("ap_time")),
                ]
                for c, val in enumerate(cells):
                    item = QTableWidgetItem(val)
                    item.setTextAlignment(Qt.AlignCenter)
                    self.bill_page_apply_table.setItem(r, c, item)

                # 操作按钮（查看详情 + 删除）
                btn_widget = QWidget()
                btn_layout = QHBoxLayout(btn_widget)
                btn_layout.setContentsMargins(4, 4, 4, 4)
                btn_layout.setSpacing(6)
                detail_btn = QPushButton("查看详情")
                detail_btn.setObjectName("GhostButton")
                detail_btn.setFixedSize(90, 30)
                detail_btn.clicked.connect(lambda checked=False, aid=ap["ap_id"]: self.show_apply_detail(aid))
                btn_layout.addWidget(detail_btn)
                del_btn = QPushButton("删除")
                del_btn.setObjectName("RejectButton")
                del_btn.setFixedSize(70, 30)
                del_btn.clicked.connect(lambda checked=False, aid=ap["ap_id"]: self.delete_apply(aid))
                btn_layout.addWidget(del_btn)
                btn_layout.addStretch()
                btn_widget.setLayout(btn_layout)
                self.bill_page_apply_table.setCellWidget(r, 5, btn_widget)
        elif self.role == "finance":
            #财务经理直接显示全部申请
            ap_list_display = ap_list_all
            self.bill_page_apply_table.setRowCount(len(ap_list_display))
            for r, ap in enumerate(ap_list_display):
                stat_text = APPLY_STATE_NAMES[ap["ap_audit_step"]]
                cells = [
                    str(ap["ap_id"]),
                    ap.get("bl_name", ""),
                    self.format_money(ap["ap_amt"]),
                    stat_text,
                    self.format_datetime(ap.get("ap_time")),
                ]
                for c, val in enumerate(cells):
                    item = QTableWidgetItem(val)
                    item.setTextAlignment(Qt.AlignCenter)
                    self.bill_page_apply_table.setItem(r, c, item)
                # 操作按钮（查看详情 + 删除）
                btn_widget = QWidget()
                btn_layout = QHBoxLayout(btn_widget)
                btn_layout.setContentsMargins(4, 4, 4, 4)
                btn_layout.setSpacing(6)
                detail_btn = QPushButton("查看详情")
                detail_btn.setObjectName("GhostButton")
                detail_btn.setFixedSize(90, 30)
                detail_btn.clicked.connect(lambda checked=False, aid=ap["ap_id"]: self.show_apply_detail(aid))
                btn_layout.addWidget(detail_btn)
                del_btn = QPushButton("删除")
                del_btn.setObjectName("RejectButton")
                del_btn.setFixedSize(70, 30)
                del_btn.clicked.connect(lambda checked=False, aid=ap["ap_id"]: self.delete_apply(aid))
                btn_layout.addWidget(del_btn)
                btn_layout.addStretch()
                btn_widget.setLayout(btn_layout)
                self.bill_page_apply_table.setCellWidget(r, 5, btn_widget)
        else:
            self.bill_page_apply_table.setRowCount(0)

        # 5. 更新报销审批页面的“我的报销草稿与记录”表格（使用全部数据）
        if self.role == "employee" and hasattr(self, 'apply_history_table'):
            self.apply_history_table.setRowCount(len(ap_list_all))
            for r, ap in enumerate(ap_list_all):
                stat_text = APPLY_STATE_NAMES[ap["ap_audit_step"]]
                cells = [
                    str(ap["ap_id"]),
                    ap.get("bl_name", ""),
                    self.get_bl_text(ap["bl_type"]),
                    self.format_money(ap["ap_amt"]),
                    stat_text,
                    self.format_datetime(ap.get("ap_time")),
                    self.format_rmk(ap.get("bl_rmk"))
                ]
                for c, val in enumerate(cells):
                    item = QTableWidgetItem(val)
                    item.setTextAlignment(Qt.AlignCenter)
                    self.apply_history_table.setItem(r, c, item)
        elif hasattr(self, 'apply_history_table'):
            self.apply_history_table.setRowCount(0)
        # 6. 更新审批待办表格
        if self.role in ("leader", "manager", "finance"):
            # 先获取所有待审批单据
            if self.role == "leader":
                audit_list = query_AP_by_eid(self.user["u_id"])
            elif self.role == "manager":
                audit_list = query_AP_manager_all()
            else:  # finance
                audit_list = query_AP_for_finance()
            audit_list.sort(key=lambda x: x.get("ap_time", datetime.min), reverse=True)
            # 根据选中的员工筛选
            if hasattr(self, 'audit_employee_combo'):
                selected_uid = self.audit_employee_combo.currentData()
                if selected_uid is not None:
                    audit_list = [ap for ap in audit_list if ap["u_prop"] == selected_uid]

                date_start = self.audit_date_start.date().toString("yyyy-MM-dd")
                date_end = self.audit_date_end.date().toString("yyyy-MM-dd")
                audit_list = [ap for ap in audit_list if date_start <= str(ap["ap_time"])[:10] <= date_end]

                status_key = self.audit_status_combo.currentData()
                if status_key:
                    audit_list = [ap for ap in audit_list if ap["ap_audit_step"] == status_key]

            self.audit_table.setRowCount(len(audit_list))
            for r, ap in enumerate(audit_list):
                # 列索引：0:申请ID, 1:申请人, 2:金额, 3:申请时间, 4:操作, 5:附件, 6:单据状态
                item_id = QTableWidgetItem(str(ap["ap_id"]))
                item_prop = QTableWidgetItem(ap["prop_name"])
                item_amt = QTableWidgetItem(self.format_money(ap["ap_amt"]))
                item_time = QTableWidgetItem(self.format_datetime(ap.get("ap_time")))
                item_status = QTableWidgetItem(APPLY_STATE_NAMES[ap["ap_audit_step"]])

                # ---- 操作按钮 ----
                btn_widget = QWidget()
                btn_layout = QHBoxLayout(btn_widget)
                btn_layout.setContentsMargins(4, 4, 4, 4)
                btn_layout.setSpacing(6)
                pass_btn = QPushButton("通过")
                reject_btn = QPushButton("驳回")
                pass_btn.setObjectName("ApproveButton")
                reject_btn.setObjectName("RejectButton")
                pass_btn.clicked.connect(lambda checked=False, aid=ap["ap_id"]: self.audit_pass(aid))
                reject_btn.clicked.connect(lambda checked=False, aid=ap["ap_id"]: self.audit_reject(aid))
                btn_layout.addWidget(pass_btn)
                btn_layout.addWidget(reject_btn)
                btn_layout.addStretch()
                btn_widget.setLayout(btn_layout)

                # ---- 附件按钮 ----
                att_widget = QWidget()
                att_layout = QHBoxLayout(att_widget)
                att_layout.setContentsMargins(4, 4, 4, 4)
                att_btn = QPushButton("📎 附件")
                att_btn.setFixedSize(90, 32)  # 固定宽高，保证可见
                att_btn.setStyleSheet("""
                    QPushButton {
                        background-color: #eef4fb;
                        color: #1f3b68;
                        border: 1px solid #dbe5ef;
                        border-radius: 6px;
                        font-size: 13px;
                        font-weight: bold;
                        padding: 4px 8px;
                    }
                    QPushButton:hover {
                        background-color: #dbe7f6;
                    }
                """)
                att_btn.clicked.connect(lambda checked=False, aid=ap["ap_id"]: self.show_attachments_dialog(aid))
                att_layout.addWidget(att_btn)
                att_layout.addStretch()
                att_widget.setLayout(att_layout)

                # ---- 设置单元格 ----
                self.audit_table.setItem(r, 0, item_id)
                self.audit_table.setItem(r, 1, item_prop)
                self.audit_table.setItem(r, 2, item_amt)
                self.audit_table.setItem(r, 3, item_time)
                self.audit_table.setCellWidget(r, 4, btn_widget)
                self.audit_table.setCellWidget(r, 5, att_widget)
                self.audit_table.setItem(r, 6, item_status)
        # 7. 更新图表
        self._update_charts(ap_list_all)

    def delete_apply(self, ap_id):
        """删除指定的报销申请（所有人均可删除，删除前弹窗确认）"""
        # 获取申请信息，用于显示状态
        conn = get_db()
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute("SELECT ap_audit_step, bl_name FROM Application WHERE ap_id = %s", (ap_id,))
        ap = cursor.fetchone()
        cursor.close()
        conn.close()

        if not ap:
            QMessageBox.warning(self, "错误", "该申请已不存在")
            return

        status = ap["ap_audit_step"]
        status_name = APPLY_STATE_NAMES.get(status, status)
        bill_name = ap.get("bl_name", "未命名账单")

        # 构建确认消息
        msg = f"您确定要删除账单「{bill_name}」(申请ID: {ap_id}) 吗？\n"
        msg += f"当前状态：{status_name}\n"
        if status == "approved":
            msg += "\n⚠️ 警告：此账单已通过审批，删除后将永久消失，不可恢复！"
        else:
            msg += "\n删除后所有关联数据（审批记录、附件等）将被永久移除。"

        reply = QMessageBox.question(
            self,
            "确认删除",
            msg,
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return

        try:
            delete_application(ap_id)
            QMessageBox.information(self, "完成", "账单已成功删除")
            self.refresh_data()
        except Exception as e:
            QMessageBox.critical(self, "删除失败", str(e))
    def show_apply_detail(self, ap_id):
        """弹出对话框展示申请的完整信息（表格风格）"""
        from PySide6.QtWidgets import QDialog, QVBoxLayout, QTableWidget, QTableWidgetItem, QHeaderView, QPushButton

        conn = get_db()
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute("""
            SELECT ap.*, 
                   u_prop_user.u_name AS prop_name,
                   u_recv_user.u_name AS recv_name,
                   u_first.u_name AS first_auditor_name,
                   u_second.u_name AS second_auditor_name,
                   (SELECT ar_opn FROM Audit WHERE ap_id = ap.ap_id AND u_aud = ap.first_audit_uid ORDER BY ar_id LIMIT 1) AS first_audit_opinion,
                   (SELECT ar_opn FROM Audit WHERE ap_id = ap.ap_id AND u_aud = ap.second_audit_uid ORDER BY ar_id LIMIT 1) AS second_audit_opinion
            FROM Application ap
            LEFT JOIN User u_prop_user ON ap.u_prop = u_prop_user.u_id
            LEFT JOIN User u_recv_user ON ap.u_recv = u_recv_user.u_id
            LEFT JOIN User u_first ON ap.first_audit_uid = u_first.u_id
            LEFT JOIN User u_second ON ap.second_audit_uid = u_second.u_id
            WHERE ap.ap_id = %s
        """, (ap_id,))
        data = cursor.fetchone()
        cursor.close()
        conn.close()

        if not data:
            QMessageBox.warning(self, "错误", f"未找到申请 ID {ap_id} 的记录")
            return

        # 调试输出（运行后查看控制台）
        print("=== 申请详情数据 ===")
        for k, v in data.items():
            print(f"{k}: {v}")
        print("===================")

        dialog = QDialog(self)
        dialog.setWindowTitle(f"申请详情 - ID: {ap_id}")
        dialog.setModal(True)
        dialog.resize(600, 500)

        layout = QVBoxLayout(dialog)

        table = QTableWidget()
        table.setColumnCount(2)
        table.setHorizontalHeaderLabels(["字段", "值"])

        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        table.verticalHeader().setVisible(False)
        table.setEditTriggers(QTableWidget.NoEditTriggers)
        table.setAlternatingRowColors(True)

        # 定义字段映射（中文标签, 字段名, 转换函数）
        field_map = [
            ("申请ID", "ap_id", str),
            ("账单名称", "bl_name", str),
            ("申请金额", "ap_amt", lambda v: f"¥ {float(v or 0):.2f}"),
            ("申请时间", "ap_time", self.format_datetime),
            ("申请人", "prop_name", str),
            ("收款人", "recv_name", str),
            ("账单类型", "bl_type", self.get_bl_text),
            ("消费门店", "pl_name", str),
            ("支付方式", "py_name", str),
            ("消费目的", "ctg_name", str),
            ("消费时间", "bl_time", self.format_datetime),
            ("备注", "bl_rmk", str),
            ("单据状态", "ap_audit_step", lambda v: APPLY_STATE_NAMES.get(v, v)),
            ("初审人", "first_auditor_name", str),
            ("初审意见", "first_audit_opinion", str),
            ("终审人", "second_auditor_name", str),
            ("终审意见", "second_audit_opinion", str),
        ]
        table.setWordWrap(True)
        table.setRowCount(len(field_map))
        for row, (label, field, converter) in enumerate(field_map):
            value = data.get(field)
            if value is None:
                display = ""
            else:
                try:
                    display = converter(value)
                except Exception as e:
                    display = f"[转换错误: {e}]"
            item_label = QTableWidgetItem(label)
            item_label.setFont(QFont("Microsoft YaHei", 10, QFont.Bold))
            item_value = QTableWidgetItem(str(display))
            table.setItem(row, 0, item_label)
            table.setItem(row, 1, item_value)

        # 行高自适应
        table.resizeRowsToContents()
        layout.addWidget(table)

        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(dialog.accept)
        close_btn.setObjectName("PrimaryButton")
        layout.addWidget(close_btn)

        dialog.exec()

    def get_opinion(self, title, label, default=""):
        """弹出自定义意见输入对话框，返回 (意见文本, 是否确认)"""
        from PySide6.QtWidgets import QDialog, QVBoxLayout, QLabel, QTextEdit, QDialogButtonBox

        dialog = QDialog(self)
        dialog.setWindowTitle(title)
        dialog.setModal(True)
        dialog.resize(450, 250)

        # 设置样式，确保文字清晰
        dialog.setStyleSheet("""
            QDialog {
                background-color: #ffffff;
            }
            QLabel {
                color: #000000;
                font-size: 14px;
            }
            QTextEdit {
                background-color: #ffffff;
                color: #000000;
                border: 1px solid #d7e1ee;
                border-radius: 6px;
                padding: 8px;
            }
            QPushButton {
                background-color: #2563eb;
                color: #ffffff;
                border: none;
                border-radius: 6px;
                padding: 8px 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #1d4ed8;
            }
            QPushButton[text="Cancel"] {
                background-color: #eef4fb;
                color: #1f3b68;
            }
            QPushButton[text="Cancel"]:hover {
                background-color: #dbe7f6;
            }
        """)

        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel(label))

        text_edit = QTextEdit()
        text_edit.setPlainText(default)
        text_edit.setMinimumHeight(100)
        layout.addWidget(text_edit)

        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(dialog.accept)
        button_box.rejected.connect(dialog.reject)
        layout.addWidget(button_box)

        result = dialog.exec()
        if result == QDialog.Accepted:
            return text_edit.toPlainText().strip(), True
        else:
            return "", False

    def show_attachments_dialog(self, ap_id):
        """弹出对话框显示该申请的所有附件，并提供下载"""
        from PySide6.QtWidgets import QDialog, QVBoxLayout, QListWidget, QPushButton, QFileDialog, QMessageBox
        conn = get_db()
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute("SELECT att_id, file_name, file_path FROM Attachment WHERE ap_id=%s", (ap_id,))
        attachments = cursor.fetchall()
        cursor.close()
        conn.close()
        if not attachments:
            QMessageBox.information(self, "提示", "该申请暂无附件")
            return

        dialog = QDialog(self)
        dialog.setWindowTitle("附件列表")
        dialog.setModal(True)
        dialog.resize(400, 300)
        layout = QVBoxLayout(dialog)

        list_widget = QListWidget()
        for att in attachments:
            item = QListWidgetItem(att['file_name'])
            item.setData(Qt.UserRole, att['att_id'])   # 将附件ID存储在数据中，不显示
            list_widget.addItem(item)
        layout.addWidget(list_widget)

        download_btn = QPushButton("下载选中的附件")
        download_btn.clicked.connect(lambda: self.download_selected_attachment(ap_id, list_widget, dialog))
        layout.addWidget(download_btn)

        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(dialog.accept)
        layout.addWidget(close_btn)

        dialog.exec()

    def download_selected_attachment(self, ap_id, list_widget, parent_dialog):
        """下载选中的附件"""
        from PySide6.QtWidgets import QFileDialog, QMessageBox
        current_item = list_widget.currentItem()
        if not current_item:
            QMessageBox.warning(parent_dialog, "提示", "请先选择一个附件")
            return
        # 从item文本中提取att_id
        att_id = current_item.data(Qt.UserRole)
        if att_id is None:
            QMessageBox.warning(parent_dialog, "错误", "无法获取附件信息")
            return
        conn = get_db()
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute("SELECT file_path, file_name FROM Attachment WHERE att_id=%s", (att_id,))
        att = cursor.fetchone()
        cursor.close()
        conn.close()
        if not att or not os.path.exists(att["file_path"]):
            QMessageBox.warning(parent_dialog, "错误", "附件文件不存在")
            return
        # 选择保存位置
        save_path, _ = QFileDialog.getSaveFileName(
            parent_dialog, "保存附件", att["file_name"], "所有文件 (*.*)"
        )
        if save_path:
            try:
                shutil.copy2(att["file_path"], save_path)
                QMessageBox.information(parent_dialog, "完成", f"附件已保存至：{save_path}")
            except Exception as e:
                QMessageBox.critical(parent_dialog, "下载失败", str(e))
    def verify_and_show_total(self):
        from PySide6.QtWidgets import QDialog, QFormLayout, QLineEdit, QDialogButtonBox, QVBoxLayout

        dialog = QDialog(self)
        dialog.setWindowTitle("身份验证")
        dialog.setModal(True)
        dialog.setStyleSheet("""
                QDialog {
                    background: #ffffff;
                }
                QLabel {
                    color: #000000;
                    font-size: 14px;
                }
                QLineEdit {
                    background: #ffffff;
                    color: #000000;
                    border: 1px solid #d0d0d0;
                    border-radius: 6px;
                    padding: 6px;
                }
                QPushButton {
                    background-color: #2563eb;
                    color: #ffffff;
                    border: none;
                    border-radius: 6px;
                    padding: 8px 16px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #1d4ed8;
                }
                QDialogButtonBox QPushButton[text="Cancel"] {
                    background-color: #eef4fb;
                    color: #1f3b68;
                }
                QDialogButtonBox QPushButton[text="Cancel"]:hover {
                    background-color: #dbe7f6;
                }
            """)

        layout = QVBoxLayout(dialog)

        form = QFormLayout()
        name_edit = QLineEdit()
        name_edit.setPlaceholderText("请输入您的姓名")
        pwd_edit = QLineEdit()
        pwd_edit.setEchoMode(QLineEdit.Password)
        pwd_edit.setPlaceholderText("请输入登录密码")
        form.addRow("姓名", name_edit)
        form.addRow("密码", pwd_edit)
        layout.addLayout(form)

        btn_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btn_box.accepted.connect(dialog.accept)
        btn_box.rejected.connect(dialog.reject)
        layout.addWidget(btn_box)

        if dialog.exec() == QDialog.Accepted:
            name = name_edit.text().strip()
            pwd = pwd_edit.text().strip()
            # 验证姓名和密码是否与当前登录用户匹配
            if name == self.user["u_name"] and verify_password(pwd, self.user["u_pwd"]):
                self._secret_revealed = True
                # 更新显示总额
                self.stat_total_amount.setText(f"¥ {self._secret_total_value:.2f}")
                self.stat_total_amount.setVisible(True)
                self.total_auth_btn.setVisible(False)
                QMessageBox.information(self, "验证通过", "消费总额已显示")
            else:
                QMessageBox.warning(self, "验证失败", "姓名或密码错误，请重试")

    def open_budget_dialog(self):
        if self.role != "finance":
            return
        if not self.verify_user_identity():
            return
        dept_id = self.dept_combo.currentData()
        if dept_id is None:
            QMessageBox.warning(self, "错误", "请选择一个部门")
            return
        bud = get_BUD_by_dept_id(dept_id)
        if not bud:
            QMessageBox.warning(self, "错误", "当前部门暂无预算，请联系管理员创建")
            return

        dialog = QDialog(self)
        dialog.setWindowTitle(f"设置部门预算 - {self.dept_combo.currentText()}")
        dialog.setStyleSheet("""
            QDialog { background: #ffffff; }
            QLabel { color: #000000; }
            QDoubleSpinBox { background: #ffffff; color: #000000; }
            QDialogButtonBox QPushButton { color: #000000; }
        """)
        layout = QFormLayout(dialog)
        total_edit = QDoubleSpinBox()
        total_edit.setRange(0, 999999999)
        total_edit.setDecimals(2)
        total_edit.setPrefix("¥ ")
        total_edit.setValue(float(bud["bud_total"]))
        warn_edit = QDoubleSpinBox()
        warn_edit.setRange(0, 999999999)
        warn_edit.setDecimals(2)
        warn_edit.setPrefix("¥ ")
        warn_edit.setValue(float(bud["bud_warn"]))
        layout.addRow("预算总额", total_edit)
        layout.addRow("预警阈值", warn_edit)
        btn_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btn_box.accepted.connect(dialog.accept)
        btn_box.rejected.connect(dialog.reject)
        layout.addRow(btn_box)

        if dialog.exec() == QDialog.Accepted:
            new_total = total_edit.value()
            new_warn = warn_edit.value()
            if new_total <= 0:
                QMessageBox.warning(self, "错误", "预算总额必须大于0")
                return
            if new_warn < 0:
                QMessageBox.warning(self, "错误", "预警阈值不能为负数")
                return
            with get_db() as conn:
                cursor = conn.cursor()
                cursor.execute("UPDATE Budget SET bud_total=%s, bud_warn=%s WHERE dept_id=%s",
                               (new_total, new_warn, dept_id))
                cursor.execute("UPDATE Budget SET bud_remain = LEAST(bud_remain, bud_total) WHERE dept_id=%s",
                               (dept_id,))
                conn.commit()
            QMessageBox.information(self, "成功", "部门预算已更新")
            self.refresh_data()
    def import_database(self, file_path):
        """从SQL文件恢复数据库"""
        if not os.path.exists(file_path):
            QMessageBox.warning(self, "错误", "文件不存在")
            return False

        conn = get_db()
        cursor = conn.cursor()

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                sql_content = f.read()

            statements = []
            for line in sql_content.split(";"):
                stmt = line.strip()
                if stmt and not stmt.startswith("--"):
                    statements.append(stmt)

            for stmt in statements:
                try:
                    cursor.execute(stmt)
                except Exception as e:
                    QMessageBox.warning(self, "导入错误", f"执行语句失败：\n{stmt[:200]}\n错误：{str(e)}")
                    conn.rollback()
                    cursor.close()
                    conn.close()
                    return False
            conn.commit()
            QMessageBox.information(self, "成功", "数据库恢复完成")
            return True
        except Exception as e:
            QMessageBox.critical(self, "导入失败", str(e))
            return False
        finally:
            cursor.close()
            conn.close()

    def auto_backup(self):
        """定时自动备份"""
        if self.role != "finance":
            return
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        file_path = os.path.join(self.backup_dir, f"backup_{timestamp}.sql")
        try:
            # 传入当前用户ID，由 export_database 决定是否过滤
            self.export_database(file_path, user_id=self.user["u_id"])
            self.clean_old_backups(keep=30)
        except Exception as e:
            print(f"自动备份失败：{e}")
    def clean_old_backups(self, keep=30):
        """保留最近备份文件"""
        files = [f for f in os.listdir(self.backup_dir) if f.startswith("backup_") and f.endswith(".sql")]
        if len(files) <= keep:
            return
        files.sort()
        for f in files[:-keep]:
            os.remove(os.path.join(self.backup_dir, f))

    def show_backup_dialog(self):
        """弹出备份管理对话框"""
        if self.role != "finance":
            QMessageBox.warning(self, "权限不足", "只有财务经理才能进行备份管理操作！")
            return
        if not self.verify_user_identity():
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("备份管理")
        dialog.setModal(True)
        layout = QVBoxLayout(dialog)

        btn_export = QPushButton("立即备份（导出SQL）")
        btn_export.clicked.connect(lambda: self.manual_export(dialog))
        layout.addWidget(btn_export)

        btn_import = QPushButton("恢复备份（导入SQL）")
        btn_import.clicked.connect(lambda: self.manual_import(dialog))
        layout.addWidget(btn_import)

        btn_open_dir = QPushButton("打开备份目录")
        btn_open_dir.clicked.connect(lambda: os.startfile(self.backup_dir) if os.name == 'nt' else None)
        layout.addWidget(btn_open_dir)

        auto_frame = QGroupBox("自动备份设置")
        auto_layout = QHBoxLayout(auto_frame)
        self.backup_interval_spin = QSpinBox()
        self.backup_interval_spin.setRange(1, 720)
        self.backup_interval_spin.setValue(24)
        self.backup_interval_spin.setSuffix(" 小时")
        auto_layout.addWidget(QLabel("间隔："))
        auto_layout.addWidget(self.backup_interval_spin)
        btn_apply_interval = QPushButton("应用")
        btn_apply_interval.clicked.connect(self.apply_backup_interval)
        auto_layout.addWidget(btn_apply_interval)
        layout.addWidget(auto_frame)

        status_label = QLabel(f"当前备份目录：{self.backup_dir}")
        layout.addWidget(status_label)

        dialog.exec()

    def verify_password_before_export(self, parent_dialog):
        from PySide6.QtWidgets import QDialog, QVBoxLayout, QFormLayout, QLineEdit, QDialogButtonBox, QMessageBox
        dialog = QDialog(parent_dialog)
        dialog.setWindowTitle("身份验证")
        dialog.setModal(True)
        dialog.resize(300, 120)
        layout = QVBoxLayout(dialog)
        form = QFormLayout()
        pwd_edit = QLineEdit()
        pwd_edit.setEchoMode(QLineEdit.Password)
        pwd_edit.setPlaceholderText("请输入登录密码")
        form.addRow("密码", pwd_edit)
        layout.addLayout(form)
        btn_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btn_box.accepted.connect(dialog.accept)
        btn_box.rejected.connect(dialog.reject)
        layout.addWidget(btn_box)

        if dialog.exec() != QDialog.Accepted:
            return False
        password = pwd_edit.text().strip()
        if not password:
            QMessageBox.warning(parent_dialog, "提示", "密码不能为空")
            return False
        if verify_password(password, self.user["u_pwd"]):
            return True
        else:
            QMessageBox.warning(parent_dialog, "验证失败", "密码错误，请重新尝试")
            return False
    def manual_export(self, parent_dialog):
        # ---------- 二次身份验证 ----------
        if not self.verify_password_before_export(parent_dialog):
            return
        if self.role == "finance":
            user_id = None  # None 表示全部
        elif self.role in ("leader", "manager"):
            user_id = self.user["u_id"]
        else:  # employee
            user_id = self.user["u_id"]

        from PySide6.QtWidgets import QFileDialog
        default_name = f"backup_{self.user['u_name']}_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.sql"
        default_path = os.path.join(self.backup_dir, default_name)
        file_path, _ = QFileDialog.getSaveFileName(
            parent_dialog, "保存备份", default_path, "SQL文件 (*.sql)"
        )
        if file_path:
            try:
                self.export_database(file_path, user_id=user_id)
                QMessageBox.information(parent_dialog, "完成", f"备份已保存至：{file_path}")
            except Exception as e:
                QMessageBox.critical(parent_dialog, "错误", str(e))
    def manual_import(self, parent_dialog):
        """手动导入"""
        from PySide6.QtWidgets import QFileDialog
        file_path, _ = QFileDialog.getOpenFileName(
            parent_dialog, "选择备份文件", self.backup_dir, "SQL文件 (*.sql)"
        )
        if file_path:
            if self.import_database(file_path):
                self.refresh_data()
    def apply_backup_interval(self):
        """更新自动备份间隔"""
        hours = self.backup_interval_spin.value()
        self.auto_backup_timer.setInterval(hours * 3600 * 1000)
        QMessageBox.information(self, "已更新", f"自动备份间隔已设为 {hours} 小时")

    def export_database(self, file_path=None, user_id=None):
        """
        导出数据库全部表，若 user_id 指定则只导出该用户相关的数据（Application 中 u_prop = user_id）
        """
        if not file_path:
            timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            file_path = os.path.join(self.backup_dir, f"backup_{timestamp}.sql")

        conn = get_db()
        cursor = conn.cursor()

        # 获取所有表名
        cursor.execute("SHOW TABLES")
        tables = [row[0] for row in cursor.fetchall()]

        sql_lines = []
        sql_lines.append("SET FOREIGN_KEY_CHECKS=0;")

        for table in tables:
            cursor.execute(f"SHOW CREATE TABLE `{table}`")
            create_sql = cursor.fetchone()[1]
            sql_lines.append(f"DROP TABLE IF EXISTS `{table}`;")
            sql_lines.append(f"{create_sql};")

            # ---------- 数据导出（按用户过滤） ----------
            if user_id is not None and table in ("Application", "Bill", "Audit", "Attachment"):
                # 只导出与指定用户相关的记录
                if table == "Application":
                    query = f"SELECT * FROM `{table}` WHERE u_prop = %s"
                    params = (user_id,)
                elif table == "Bill":
                    # Bill 通过 ap_id 关联 Application
                    query = f"""
                        SELECT b.* FROM `{table}` b
                        JOIN Application a ON b.ap_id = a.ap_id
                        WHERE a.u_prop = %s
                    """
                    params = (user_id,)
                elif table == "Audit":
                    # Audit 通过 ap_id 关联 Application
                    query = f"""
                        SELECT au.* FROM `{table}` au
                        JOIN Application a ON au.ap_id = a.ap_id
                        WHERE a.u_prop = %s
                    """
                    params = (user_id,)
                elif table == "Attachment":
                    query = f"""
                        SELECT att.* FROM `{table}` att
                        JOIN Application a ON att.ap_id = a.ap_id
                        WHERE a.u_prop = %s
                    """
                    params = (user_id,)
                else:
                    query = f"SELECT * FROM `{table}`"
                    params = None
            else:
                query = f"SELECT * FROM `{table}`"
                params = None

            cursor.execute(query, params) if params else cursor.execute(query)
            rows = cursor.fetchall()
            if rows:
                col_names = [desc[0] for desc in cursor.description]
                for row in rows:
                    values = []
                    for val in row:
                        if val is None:
                            values.append("NULL")
                        elif isinstance(val, (int, float)):
                            values.append(str(val))
                        else:
                            escaped = str(val).replace("'", "''")
                            values.append(f"'{escaped}'")
                    value_str = ", ".join(values)
                    sql_lines.append(f"INSERT INTO `{table}` ({', '.join(col_names)}) VALUES ({value_str});")

        sql_lines.append("SET FOREIGN_KEY_CHECKS=1;")

        with open(file_path, "w", encoding="utf-8") as f:
            f.write("\n".join(sql_lines))

        cursor.close()
        conn.close()
        return file_path
    def init_ui(self):
        try:
            central = QWidget()
            self.setCentralWidget(central)
            main_layout = QHBoxLayout(central)
            main_layout.setContentsMargins(20, 20, 20, 20)
            main_layout.setSpacing(16)

            sidebar = QFrame()
            sidebar.setObjectName("Sidebar")
            sidebar.setFixedWidth(248)
            add_shadow(sidebar, blur=24, y=6, color=(17, 24, 39, 60))
            sidebar_layout = QVBoxLayout(sidebar)
            sidebar_layout.setContentsMargins(20, 22, 20, 20)
            sidebar_layout.setSpacing(12)

            # ---------- 用户徽章 ----------
            user_badge = QFrame()
            user_badge.setObjectName("UserBadge")
            user_layout = QVBoxLayout(user_badge)
            user_layout.setContentsMargins(14, 12, 14, 12)
            user_name = QLabel(anonymize_name(self.user["u_name"]))
            user_name.setObjectName("SidebarText")
            user_role = QLabel(ROLE_NAMES.get(self.role, "系统用户"))
            user_role.setObjectName("BadgeText")
            user_layout.addWidget(user_name)
            user_layout.addWidget(user_role)
            sidebar_layout.addWidget(user_badge)
            sidebar_layout.addSpacing(18)

            # ---------- 导航按钮 ----------
            self.nav_buttons = {}
            nav_list = ["主页面", "账单查询", "报销审批", "查看图表"]
            if self.role == "finance":
                nav_list.append("资金管理")
            for idx, section_key in enumerate(nav_list):
                if section_key == "报销审批":
                    if self.role in ("leader", "manager", "finance"):
                        display_text = "审批报销单"
                    else:
                        display_text = "报销审批"
                else:
                    display_text = section_key
                btn = self._nav_item(display_text, active=(idx == 0))
                btn.clicked.connect(lambda checked=False, sec=section_key: self.switch_section(sec))
                self.nav_buttons[section_key] = btn
                sidebar_layout.addWidget(btn)
            sidebar_layout.addStretch()

            # ---------- 品牌标识 ----------
            brand = QLabel("账单管理系统")
            brand.setObjectName("BrandTitle")
            brand_sub = QLabel("Bill Management")
            brand_sub.setObjectName("BrandSub")
            sidebar_layout.addWidget(brand)
            sidebar_layout.addWidget(brand_sub)
            main_layout.addWidget(sidebar)

            content = QWidget()
            content.setMinimumWidth(920)
            right_layout = QVBoxLayout(content)
            right_layout.setContentsMargins(0, 0, 0, 0)
            right_layout.setSpacing(14)

            # ---------- 顶栏 ----------
            top_bar = QFrame()
            top_bar.setObjectName("TopBar")
            add_shadow(top_bar, blur=18, y=4, color=(18, 31, 53, 24))
            top_layout = QHBoxLayout(top_bar)
            top_layout.setContentsMargins(20, 16, 20, 16)

            top_title_box = QVBoxLayout()
            self.page_title = QLabel("主页面")
            self.page_title.setObjectName("PageTitle")

            # 先定义副标题默认文本
            subtitle_text = "查看消费概览，快速进入账单录入、报销审批和图表分析"
            # 如果有企业电话，追加显示
            if self.enterprise_phone:
                subtitle_text += f"  |  企业电话：{self.enterprise_phone}"

            self.page_sub = QLabel(subtitle_text)
            self.page_sub.setObjectName("PageSub")
            top_title_box.addWidget(self.page_title)
            top_title_box.addWidget(self.page_sub)

            top_layout.addLayout(top_title_box)
            top_layout.addStretch()

            # 后续财务经理按钮等保持不变...
            if self.role == "finance":
                budget_btn = QPushButton("设置预算")
                budget_btn.setObjectName("PrimaryButton")
                budget_btn.clicked.connect(self.open_budget_dialog)
                top_layout.addWidget(budget_btn)
                # 导出报表（仅财务经理）
                export_btn = QPushButton("导出报表")
                export_btn.setObjectName("SecondaryButton")
                export_btn.clicked.connect(self.export_statistics_report)
                top_layout.addWidget(export_btn)
            backup_btn = QPushButton("备份管理")
            backup_btn.setObjectName("SecondaryButton")
            backup_btn.clicked.connect(self.show_backup_dialog)
            backup_btn.setVisible(self.role == "finance")
            top_layout.addWidget(backup_btn)
            right_layout.addWidget(top_bar)
            self.fund_page = self._build_fund_management_page() if self.role == "finance" else QWidget()
            self.fund_page.hide()
            right_layout.addWidget(self.fund_page, 1)
            # ---------- 财务经理部门选择器 ----------
            if self.role == "finance":
                dept_selector = QHBoxLayout()
                dept_selector.addWidget(QLabel("选择部门:"))
                dept_selector.addWidget(self.dept_combo, 1)
                dept_selector.addStretch()
                dept_widget = QWidget()
                dept_widget.setLayout(dept_selector)
                dept_widget.setStyleSheet("""
                        QWidget {
                            background: #ffffff;
                            border: 1px solid #e3eaf3;
                            border-radius: 18px;
                            padding: 8px 16px;
                        }
                        QLabel {
                            color: #172033;
                        }
                        QComboBox {
                            background: #f8fafc;
                            border: 1px solid #d7e1ee;
                            border-radius: 10px;
                            padding: 5px 10px;
                            color: #172033;
                        }
                        QComboBox::drop-down {
                            border: none;
                            background: transparent;
                        }
                        QComboBox QAbstractItemView {
                            background: white;
                            color: #172033;
                            selection-background-color: #dbeafe;
                        }
                    """)
                right_layout.insertWidget(2, dept_widget)

            # ---------- 统计卡片 ----------
            stat_grid = QGridLayout()
            stat_grid.setHorizontalSpacing(12)
            stat_grid.setVerticalSpacing(12)

            default_bill_label = QLabel("0")
            default_amount_label = QLabel("¥ 0.00")
            default_date_label = QLabel("-")

            try:
                if self.role == "finance":
                    bill_card, self.stat_bill_count = self._build_stat_card("账单数量", "0", "当前用户",
                                                                            "StatAccentBlue")

                    # ---- 剩余预算卡片 ----
                    amount_card, self.stat_total_amount = self._build_stat_card("剩余预算", "****",
                                                                                "当前部门可用的预算额度",
                                                                                "StatAccentGreen")
                    self.stat_total_amount.setVisible(False)
                    self.budget_remain_btn = QPushButton("验证查看")
                    self.budget_remain_btn.setObjectName("GhostButton")
                    self.budget_remain_btn.setMinimumHeight(30)
                    amount_layout = amount_card.layout()
                    amount_layout.insertWidget(1, self.budget_remain_btn)
                    self.budget_remain_btn.clicked.connect(self.verify_and_show_budget)
                    # ---- 预警阈值卡片 ----
                    latest_card, self.stat_latest_date = self._build_stat_card("预警阈值", "****", "低于该值将警告",
                                                                               "StatAccentPurple")
                    self.stat_latest_date.setVisible(False)
                    self.budget_warn_btn = QPushButton("验证查看")
                    self.budget_warn_btn.setObjectName("GhostButton")
                    self.budget_warn_btn.setMinimumHeight(30)
                    latest_layout = latest_card.layout()
                    latest_layout.insertWidget(1, self.budget_warn_btn)
                    self.budget_warn_btn.clicked.connect(self.verify_and_show_budget)

                    # 初始化
                    self._budget_remain_value = 0.0
                    self._budget_warn_value = 0.0
                else:
                    bill_card, self.stat_bill_count = self._build_stat_card("账单数量", "0", "当前用户",
                                                                            "StatAccentBlue")
                    balance = get_user_balance(self.user['u_id'])  # 工具函数
                    amount_card, self.stat_total_amount = self._build_stat_card("拥有资金", f"¥ {balance:.2f}",
                                                                                "当前可用余额", "StatAccentGreen")
                    latest_card, self.stat_latest_date = self._build_stat_card("最近消费", "-", "消费日期",
                                                                               "StatAccentPurple")
                    # 移除验证查看相关代码
                    self.stat_total_amount.setVisible(False)
                    self.total_auth_btn = QPushButton("验证查看")
                    self.total_auth_btn.setObjectName("GhostButton")
                    self.total_auth_btn.setMinimumHeight(30)
                    amount_layout = amount_card.layout()
                    amount_layout.insertWidget(1, self.total_auth_btn)
                    self.total_auth_btn.clicked.connect(self.verify_and_show_total)
                    self._secret_revealed = False
                    self._secret_total_value = 0.0
            except Exception as e:
                import traceback
                error_msg = traceback.format_exc()
                QMessageBox.critical(
                    self,
                    "统计卡片创建错误",
                    f"创建统计卡片时发生异常：\n{str(e)}\n\n详细信息：\n{error_msg}"
                )
                self.stat_bill_count = default_bill_label
                self.stat_total_amount = default_amount_label
                self.stat_latest_date = default_date_label

                bill_card = QFrame()
                bill_card.setObjectName("StatCard")
                bill_layout = QVBoxLayout(bill_card)
                bill_layout.addWidget(QLabel("账单数量"))
                bill_layout.addWidget(self.stat_bill_count)
                bill_layout.addWidget(QLabel("数据加载失败"))

                amount_card = QFrame()
                amount_card.setObjectName("StatCard")
                amount_layout = QVBoxLayout(amount_card)
                amount_layout.addWidget(QLabel("消费总额"))
                amount_layout.addWidget(self.stat_total_amount)
                amount_layout.addWidget(QLabel("请查看控制台错误"))

                latest_card = QFrame()
                latest_card.setObjectName("StatCard")
                latest_layout = QVBoxLayout(latest_card)
                latest_layout.addWidget(QLabel("最近消费"))
                latest_layout.addWidget(self.stat_latest_date)
                latest_layout.addWidget(QLabel("-"))

                if not hasattr(self, 'total_auth_btn'):
                    self.total_auth_btn = QPushButton("验证查看")
                    self.total_auth_btn.setObjectName("GhostButton")
                    self.total_auth_btn.clicked.connect(self.verify_and_show_total)

            stat_grid.addWidget(bill_card, 0, 0)
            stat_grid.addWidget(amount_card, 0, 1)
            stat_grid.addWidget(latest_card, 0, 2)
            right_layout.addLayout(stat_grid)

            # ---------- 主页面 ----------
            self.home_page = self._build_home_page()

            # ---------- 工作区（账单查询） ----------
            self.workspace_widget = QWidget()
            workspace = QHBoxLayout(self.workspace_widget)
            workspace.setContentsMargins(0, 0, 0, 0)
            workspace.setSpacing(14)
            data_area = QVBoxLayout()
            self.filter_bl_type = QComboBox()
            self.filter_bl_type.addItem("全部", "")
            for key, name in BL_TYPE_NAMES.items():
                self.filter_bl_type.addItem(name, key)

            self.filter_ctg = QComboBox()
            self.filter_ctg.addItem("全部", "")
            for name in CONSUMPTION_PURPOSES:
                self.filter_ctg.addItem(name, name)

            self.filter_py = QComboBox()
            self.filter_py.addItem("全部", "")
            for name in PAYMENT_METHODS:
                self.filter_py.addItem(name, name)
            self.filter_status = QComboBox()
            self.filter_status.addItem("全部", "")
            for key, name in APPLY_STATE_NAMES.items():
                if key not in ("draft", "cancelled"):
                    self.filter_status.addItem(name, key)
            self.filter_bill_name = QLineEdit()
            self.filter_bill_name.setPlaceholderText("输入账单名称关键字")
            self.filter_bill_name.textChanged.connect(self.refresh_data)
            self.filter_date_start = QDateEdit()
            self.filter_date_start.setCalendarPopup(True)
            self.filter_date_start.setDate(QDate(2000, 1, 1))
            self.filter_date_start.setDisplayFormat("yyyy-MM-dd")

            self.filter_date_end = QDateEdit()
            self.filter_date_end.setCalendarPopup(True)
            self.filter_date_end.setDate(QDate.currentDate())
            self.filter_date_end.setDisplayFormat("yyyy-MM-dd")

            self.filter_amount_min = QDoubleSpinBox()
            self.filter_amount_min.setRange(0, 999999)
            self.filter_amount_min.setPrefix("¥ ")

            self.filter_amount_max = QDoubleSpinBox()
            self.filter_amount_max.setRange(0, 999999)
            self.filter_amount_max.setPrefix("¥ ")

            if self.role == "leader":
                self.employee_combo = QComboBox()
                self.employee_combo.setMinimumWidth(150)
                self.employee_combo.currentIndexChanged.connect(self.refresh_data)

            filter_frame = QFrame()
            filter_frame.setObjectName("FilterFrame")
            filter_frame.setStyleSheet("QFrame#FilterFrame { background: #f8fafc; border-radius: 10px; padding: 8px; }")
            filter_layout = QVBoxLayout(filter_frame)
            filter_layout.setSpacing(6)

            row1 = QHBoxLayout()
            row1.setSpacing(8)
            if self.role == "leader":
                row1.addWidget(QLabel("选择员工:"))
                row1.addWidget(self.employee_combo)
                row1.addWidget(QLabel("账单类型:"))
            else:
                row1.addWidget(QLabel("账单类型:"))
            row1.addWidget(self.filter_bl_type)
            row1.addWidget(QLabel("消费目的:"))
            row1.addWidget(self.filter_ctg)
            row1.addWidget(QLabel("支付方式:"))
            row1.addWidget(self.filter_py)
            row1.addWidget(QLabel("单据状态:"))
            row1.addWidget(self.filter_status)
            row1.addWidget(QLabel("账单名称:"))
            row1.addWidget(self.filter_bill_name)
            row1.addStretch()
            filter_layout.addLayout(row1)

            row2 = QHBoxLayout()
            row2.setSpacing(8)
            row2.addWidget(QLabel("日期从"))
            row2.addWidget(self.filter_date_start)
            row2.addWidget(QLabel("至"))
            row2.addWidget(self.filter_date_end)
            row2.addWidget(QLabel("金额:"))
            row2.addWidget(self.filter_amount_min)
            row2.addWidget(QLabel("-"))
            row2.addWidget(self.filter_amount_max)

            btn_filter = QPushButton("筛选")
            btn_filter.setObjectName("PrimaryButton")
            btn_filter.clicked.connect(self.apply_filter)
            btn_reset = QPushButton("重置")
            btn_reset.setObjectName("GhostButton")
            btn_reset.clicked.connect(self.reset_filter)
            row2.addWidget(btn_filter)
            row2.addWidget(btn_reset)
            row2.addStretch()
            filter_layout.addLayout(row2)

            data_area.addWidget(filter_frame)
            filter_frame.setVisible(self.role in ("employee", "leader", "finance"))

            self.table_card = QFrame()
            self.table_card.setObjectName("TableCard")
            add_shadow(self.table_card)
            table_layout = QVBoxLayout(self.table_card)
            table_layout.setContentsMargins(18, 18, 18, 18)
            table_layout.setSpacing(12)
            reimburse_sub_header = QHBoxLayout()
            reimburse_title = QLabel("账单明细")
            reimburse_title.setObjectName("SectionTitle")
            reimburse_sub_header.addWidget(reimburse_title)
            reimburse_sub_header.addStretch()
            table_layout.addLayout(reimburse_sub_header)

            self.bill_page_apply_table = QTableWidget()
            self.bill_page_apply_table.setColumnCount(6)
            self.bill_page_apply_table.setHorizontalHeaderLabels(
                ["申请ID", "账单名称", "金额", "状态", "申请时间", "操作"])
            self._style_table(self.bill_page_apply_table, min_height=240)
            table_layout.addWidget(self.bill_page_apply_table)

            data_area.addWidget(self.table_card, 1)
            workspace.addLayout(data_area, 1)

            # ---------- 报销审批页面 ----------
            self.reimburse_page = self._build_reimburse_page()

            # ---------- 图表页面 ----------
            self.stats_page = QWidget()
            self.stats_page.setStyleSheet("background-color: #f4f7fb;")
            stats_main_layout = QVBoxLayout(self.stats_page)
            stats_main_layout.setContentsMargins(0, 0, 0, 0)
            stats_main_layout.setSpacing(10)

            # 图表网格区域
            stats_layout = QGridLayout()
            stats_layout.setContentsMargins(0, 0, 0, 0)
            stats_layout.setHorizontalSpacing(14)
            stats_layout.setVerticalSpacing(14)
            self.line_chart = ChartCard("消费趋势折线图", "line")
            self.bar_chart = ChartCard("支付方式占比饼图", "pie")
            self.pie_chart = ChartCard("消费目的占比饼图", "pie")
            self.line_chart.setMinimumHeight(300)
            self.bar_chart.setMinimumHeight(300)
            self.pie_chart.setMinimumHeight(300)
            stats_layout.addWidget(self.line_chart, 0, 0, 1, 2)
            stats_layout.addWidget(self.bar_chart, 1, 0)
            stats_layout.addWidget(self.pie_chart, 1, 1)
            stats_main_layout.addLayout(stats_layout)

            # 初始隐藏其他页面，只显示主页面
            self.stats_page.hide()
            self.workspace_widget.hide()
            self.reimburse_page.hide()

            right_layout.addWidget(self.home_page, 1)
            right_layout.addWidget(self.workspace_widget, 1)
            right_layout.addWidget(self.reimburse_page, 1)
            right_layout.addWidget(self.stats_page, 1)

            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.NoFrame)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
            scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
            scroll.setWidget(content)
            main_layout.addWidget(scroll, 1)
            self._ui_initialized = True


        except Exception as e:
            import traceback
            error_msg = traceback.format_exc()
            QMessageBox.critical(
                self,
                "界面初始化严重错误",
                f"构建界面时发生严重异常：\n{str(e)}\n\n详细信息：\n{error_msg}"
            )
            error_widget = QWidget()
            error_layout = QVBoxLayout(error_widget)
            error_label = QLabel("界面加载失败，请查看错误信息并重启程序。")
            error_label.setStyleSheet("color: red; font-size: 16px; padding: 20px;")
            error_layout.addWidget(error_label)
            self.setCentralWidget(error_widget)

    def _nav_item(self, text, active=False):
        btn = QPushButton(text)
        btn.setObjectName("NavItemActive" if active else "NavItem")
        btn.setCursor(Qt.PointingHandCursor)
        btn.setMinimumHeight(48)
        return btn

    def _build_fund_management_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        title = QLabel("员工资金管理")
        title.setObjectName("PageTitle")
        layout.addWidget(title)

        self.fund_table = QTableWidget()
        self.fund_table.setColumnCount(3)
        self.fund_table.setHorizontalHeaderLabels(["员工姓名", "余额", "操作"])
        self._style_table(self.fund_table)
        layout.addWidget(self.fund_table)

        refresh_btn = QPushButton("刷新")
        refresh_btn.clicked.connect(self.load_fund_data)
        layout.addWidget(refresh_btn)
        return page

    def load_fund_data(self):
        if not hasattr(self, 'fund_table'):
            return
        # 获取当前选中的部门ID
        dept_id = self.dept_combo.currentData() if hasattr(self, 'dept_combo') else None
        with get_db() as conn:
            cursor = conn.cursor(pymysql.cursors.DictCursor)
            sql = '''
                SELECT u_id, u_name, balance FROM User
                WHERE u_role IN ('employee','leader','manager')
            '''
            params = []
            if dept_id is not None:
                sql += " AND dept_id = %s"
                params.append(dept_id)
            sql += " ORDER BY u_name"
            cursor.execute(sql, params)
            users = cursor.fetchall()
        self.fund_table.setRowCount(len(users))
        for r, user in enumerate(users):
            name_item = QTableWidgetItem(user['u_name'])
            balance = float(user['balance'] or 0)
            balance_item = QTableWidgetItem(f"¥ {balance:.2f}")
            self.fund_table.setItem(r, 0, name_item)
            self.fund_table.setItem(r, 1, balance_item)

            btn = QPushButton("收回")
            btn.setObjectName("RejectButton")
            btn.setEnabled(balance > 0)
            btn.clicked.connect(lambda checked=False, uid=user['u_id']: self.recover_fund(uid))
            self.fund_table.setCellWidget(r, 2, btn)

    def recover_fund(self, user_id):
        balance = get_user_balance(user_id)
        if balance <= 0:
            QMessageBox.information(self, "提示", "该员工余额为0，无需收回")
            return
        amount, ok = QInputDialog.getDouble(self, "收回资金", f"当前余额 {balance:.2f}，请输入收回金额：", decimals=2)
        if not ok or amount <= 0:
            return
        if amount > balance:
            QMessageBox.warning(self, "金额过大", f"不能超过余额 {balance:.2f}")
            return
        try:
            update_user_balance(user_id, -amount, 'recover', description=f'财务经理收回 {amount:.2f}')
            QMessageBox.information(self, "成功", f"已收回 {amount:.2f}")
            self.load_fund_data()
            self.refresh_data()
        except Exception as e:
            QMessageBox.critical(self, "失败", str(e))

    def verify_user_identity(self):
        """弹窗验证当前用户身份（姓名+密码）"""
        from PySide6.QtWidgets import QDialog, QFormLayout, QLineEdit, QDialogButtonBox, QVBoxLayout, QMessageBox

        dialog = QDialog(self)
        dialog.setWindowTitle("身份验证")
        dialog.setModal(True)

        # ====== 新增样式表（与验证查看对话框一致） ======
        dialog.setStyleSheet("""
            QDialog {
                background: #ffffff;
            }
            QLabel {
                color: #000000;
                font-size: 14px;
            }
            QLineEdit {
                background: #ffffff;
                color: #000000;
                border: 1px solid #d0d0d0;
                border-radius: 6px;
                padding: 6px;
            }
            QPushButton {
                background-color: #2563eb;
                color: #ffffff;
                border: none;
                border-radius: 6px;
                padding: 8px 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #1d4ed8;
            }
            QDialogButtonBox QPushButton[text="Cancel"] {
                background-color: #eef4fb;
                color: #1f3b68;
            }
            QDialogButtonBox QPushButton[text="Cancel"]:hover {
                background-color: #dbe7f6;
            }
        """)

        layout = QVBoxLayout(dialog)
        form = QFormLayout()
        name_edit = QLineEdit()
        name_edit.setPlaceholderText("请输入您的姓名")
        pwd_edit = QLineEdit()
        pwd_edit.setEchoMode(QLineEdit.Password)
        pwd_edit.setPlaceholderText("请输入登录密码")
        form.addRow("姓名", name_edit)
        form.addRow("密码", pwd_edit)
        layout.addLayout(form)
        btn_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btn_box.accepted.connect(dialog.accept)
        btn_box.rejected.connect(dialog.reject)
        layout.addWidget(btn_box)

        if dialog.exec() != QDialog.Accepted:
            return False
        name = name_edit.text().strip()
        pwd = pwd_edit.text().strip()
        if name == self.user['u_name'] and verify_password(pwd, self.user['u_pwd']):
            return True
        else:
            QMessageBox.warning(self, "验证失败", "姓名或密码错误")
            return False

    def withdraw_funds(self):
        if self.role not in ('employee', 'leader', 'manager'):
            QMessageBox.warning(self, "权限不足", "仅员工可提现")
            return
        if not self.verify_user_identity():
            return
        from PySide6.QtWidgets import QInputDialog
        balance = get_user_balance(self.user['u_id'])
        amount, ok = QInputDialog.getDouble(self, "提现", f"当前余额 {balance:.2f}，请输入提现金额：", decimals=2)
        if not ok or amount <= 0:
            return
        if amount > balance:
            QMessageBox.warning(self, "余额不足", f"当前余额 {balance:.2f}，无法提现 {amount:.2f}")
            return
        try:
            update_user_balance(self.user['u_id'], -amount, 'withdraw', description=f'员工提现 {amount:.2f}')
            QMessageBox.information(self, "成功", f"提现 {amount:.2f} 成功")
            self.refresh_data()
        except Exception as e:
            QMessageBox.critical(self, "提现失败", str(e))
    def _build_home_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)

        hero = QFrame()
        hero.setObjectName("HomeHeroCard")
        hero.setMinimumHeight(190)
        add_shadow(hero, blur=22, y=6, color=(18, 31, 53, 32))
        hero_layout = QHBoxLayout(hero)
        hero_layout.setContentsMargins(28, 24, 28, 24)
        hero_layout.setSpacing(24)

        hero_copy = QVBoxLayout()
        hero_copy.setSpacing(10)
        kicker = QLabel("账单管理 / 主页面")
        kicker.setObjectName("HomeKicker")
        title = QLabel(f"{anonymize_name(self.user['u_name'])}，欢迎回来")
        title.setObjectName("HomeHeroTitle")
        subtitle = QLabel("集中管理消费账单，快速完成录入、报销审批与图表分析。")
        subtitle.setObjectName("HomeHeroSub")
        subtitle.setWordWrap(True)
        hero_copy.addWidget(kicker)
        hero_copy.addWidget(title)
        hero_copy.addWidget(subtitle)
        hero_copy.addStretch()

        hero_actions = QHBoxLayout()
        hero_actions.setSpacing(10)
        quick_entry_btn = QPushButton("账单查询")
        quick_entry_btn.setObjectName("PrimaryButton")
        quick_entry_btn.setMinimumHeight(42)
        quick_entry_btn.clicked.connect(lambda checked=False: self.switch_section("账单查询"))
        quick_stats_btn = QPushButton("查看图表")
        quick_stats_btn.setObjectName("SecondaryButton")
        quick_stats_btn.setMinimumHeight(42)
        quick_stats_btn.clicked.connect(lambda checked=False: self.switch_section("查看图表"))
        hero_actions.addWidget(quick_entry_btn)
        hero_actions.addWidget(quick_stats_btn)
        if self.role in ('employee', 'leader', 'manager'):
            withdraw_btn = QPushButton("提现")
            withdraw_btn.setObjectName("GhostButton")
            withdraw_btn.clicked.connect(self.withdraw_funds)
            hero_actions.addWidget(withdraw_btn)
        hero_actions.addStretch()
        hero_copy.addLayout(hero_actions)

        hero_layout.addLayout(hero_copy, 2)

        hero_status = QVBoxLayout()
        hero_status.setSpacing(8)
        status_title = QLabel("当前概览")
        status_title.setObjectName("HomeKicker")
        self.home_status_label = QLabel("正在读取账单数据...")
        self.home_status_label.setObjectName("HomeHeroSub")
        self.home_status_label.setWordWrap(True)
        self.home_recent_label = QLabel("最近账单：-")
        self.home_recent_label.setObjectName("HomeHeroSub")
        self.home_recent_label.setWordWrap(True)
        hero_status.addWidget(status_title)
        hero_status.addWidget(self.home_status_label)
        hero_status.addWidget(self.home_recent_label)
        hero_status.addStretch()
        hero_layout.addLayout(hero_status, 1)

        layout.addWidget(hero)

        info_row = QHBoxLayout()
        info_row.setSpacing(14)
        overview_panel = QFrame()
        overview_panel.setObjectName("HomePanelCard")
        add_shadow(overview_panel, blur=16, y=4, color=(18, 31, 53, 18))
        overview_layout = QVBoxLayout(overview_panel)
        overview_layout.setContentsMargins(20, 18, 20, 18)
        overview_layout.setSpacing(10)
        overview_title = QLabel("使用流程")
        overview_title.setObjectName("SectionTitle")
        overview_text = QLabel("先在账单录入中保存消费记录；企业用户可提交报销；主管或组长在审批页处理申请；图表页用于查看消费趋势和结构。")
        overview_text.setObjectName("HomeActionSub")
        overview_text.setStyleSheet("font-size: 14px;")
        overview_text.setWordWrap(True)
        overview_layout.addWidget(overview_title)
        overview_layout.addWidget(overview_text)
        overview_layout.addStretch()

        focus_panel = QFrame()
        focus_panel.setObjectName("HomePanelCard")
        add_shadow(focus_panel, blur=16, y=4, color=(18, 31, 53, 18))
        focus_layout = QVBoxLayout(focus_panel)
        focus_layout.setContentsMargins(20, 18, 20, 18)
        focus_layout.setSpacing(10)
        focus_title = QLabel("当前账号")
        focus_title.setObjectName("SectionTitle")
        focus_text = QLabel(f"角色：{ROLE_NAMES.get(self.role, '系统用户')}。系统会按账号权限显示可用的审批和管理功能。")
        focus_text.setObjectName("HomeActionSub")
        focus_text.setWordWrap(True)
        focus_text.setStyleSheet("font-size: 14px;")
        focus_layout.addWidget(focus_title)
        focus_layout.addWidget(focus_text)
        focus_layout.addStretch()

        info_row.addWidget(overview_panel)
        info_row.addWidget(focus_panel)
        layout.addLayout(info_row)
        layout.addStretch()
        return page

    def _build_home_action(self, title, subtitle, button_text, handler, primary=False):
        card = QFrame()
        card.setObjectName("HomeActionCard")
        card.setMinimumHeight(150)
        add_shadow(card, blur=16, y=4, color=(18, 31, 53, 18))
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(9)
        title_label = QLabel(title)
        title_label.setObjectName("HomeActionTitle")
        subtitle_label = QLabel(subtitle)
        subtitle_label.setObjectName("HomeActionSub")
        subtitle_label.setWordWrap(True)
        button = QPushButton(button_text)
        button.setObjectName("PrimaryButton" if primary else "GhostButton")
        button.setMinimumHeight(38)
        button.clicked.connect(lambda checked=False, fn=handler: fn())
        layout.addWidget(title_label)
        layout.addWidget(subtitle_label)
        layout.addStretch()
        layout.addWidget(button)
        return card

    def export_statistics_report(self):
        """导出统计报表为 Excel（包含增强明细、状态统计和组长-员工关系）"""
        from PySide6.QtWidgets import QFileDialog
        from openpyxl.styles import PatternFill, Font, Alignment

        if self.role != "finance":
            QMessageBox.warning(self, "权限不足", "只有财务经理可以导出统计报表")
            return
        if not self.verify_user_identity():
            return
        file_path, _ = QFileDialog.getSaveFileName(
            self, "保存统计报表", "statistics_report.xlsx", "Excel文件 (*.xlsx)"
        )
        if not file_path:
            return

        try:
            import pandas as pd
        except ImportError:
            QMessageBox.critical(
                self, "缺少依赖",
                "导出 Excel 需要安装 pandas 和 openpyxl，请执行：\npip install pandas openpyxl"
            )
            return

        # ========== 1. 获取增强的申请明细数据 ==========
        with get_db() as conn:
            cursor = conn.cursor(pymysql.cursors.DictCursor)
            sql = '''
            SELECT 
                ap.ap_id,
                ap.bl_name,
                ap.ap_amt,
                ap.ap_time,
                ap.bl_time,
                ap.bl_type,
                ap.ctg_name,
                ap.py_name,
                ap.ap_audit_step,
                ap.bl_rmk,
                u_prop.u_name AS prop_name,
                dept.dept_name AS prop_dept,
                leader.u_name AS prop_leader,
                first_auditor.u_name AS first_auditor_name,
                (SELECT ar_opn FROM Audit WHERE ap_id = ap.ap_id AND u_aud = ap.first_audit_uid ORDER BY ar_id LIMIT 1) AS first_audit_opinion,
                second_auditor.u_name AS second_auditor_name,
                (SELECT ar_opn FROM Audit WHERE ap_id = ap.ap_id AND u_aud = ap.second_audit_uid ORDER BY ar_id LIMIT 1) AS second_audit_opinion
            FROM Application ap
            LEFT JOIN User u_prop ON ap.u_prop = u_prop.u_id
            LEFT JOIN Department dept ON u_prop.dept_id = dept.dept_id
            LEFT JOIN User leader ON u_prop.leader_uid = leader.u_id
            LEFT JOIN User first_auditor ON ap.first_audit_uid = first_auditor.u_id
            LEFT JOIN User second_auditor ON ap.second_audit_uid = second_auditor.u_id
            ORDER BY ap.ap_time DESC
            '''
            cursor.execute(sql)
            ap_list = cursor.fetchall()

        if not ap_list:
            QMessageBox.information(self, "提示", "当前没有可导出的数据")
            return

        df = pd.DataFrame(ap_list)
        # 时间格式化
        for col in ['ap_time', 'bl_time']:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col]).dt.strftime('%Y-%m-%d %H:%M:%S')

        # 状态、类型中文映射
        status_map = {
            'draft': '草稿', 'pending_first': '待初审', 'pending_second': '终审中',
            'approved': '已通过', 'rejected': '已驳回', 'cancelled': '已取消'
        }
        type_map = {'personal': '个人支出', 'company': '企业常规支出', 'project': '项目专项开销'}
        df['ap_audit_step'] = df['ap_audit_step'].map(status_map).fillna(df['ap_audit_step'])
        df['bl_type'] = df['bl_type'].map(type_map).fillna(df['bl_type'])

        # 重命名列（用于明细表）
        column_names = {
            'ap_id': '申请ID',
            'bl_name': '账单名称',
            'ap_amt': '金额(¥)',
            'ap_time': '申请时间',
            'bl_time': '消费时间',
            'bl_type': '账单类型',
            'ctg_name': '消费目的',
            'py_name': '支付方式',
            'ap_audit_step': '单据状态',
            'bl_rmk': '备注',
            'prop_name': '申请人',
            'prop_dept': '申请人部门',
            'prop_leader': '申请人组长',
            'first_auditor_name': '初审人',
            'first_audit_opinion': '初审意见',
            'second_auditor_name': '终审人',
            'second_audit_opinion': '终审意见'
        }
        df.rename(columns=column_names, inplace=True)

        # ========== 2. 构建统计汇总（含状态统计） ==========
        total_count = len(df)
        total_amount = df['金额(¥)'].sum() if '金额(¥)' in df.columns else 0

        # 按状态分组统计
        status_stats = df.groupby('单据状态')['金额(¥)'].agg(['count', 'sum']).reset_index()
        status_stats.columns = ['单据状态', '笔数', '金额(¥)']

        # 构建汇总数据列表
        summary_data = [
            ['指标', '数值'],
            ['总申请笔数', total_count],
            ['总金额(¥)', f"{total_amount:,.2f}"],
        ]
        for _, row in status_stats.iterrows():
            summary_data.append([f"{row['单据状态']}笔数", row['笔数']])
            summary_data.append([f"{row['单据状态']}金额(¥)", f"{row['金额(¥)']:,.2f}"])

        # 计算审批通过率
        approved_count = len(df[df['单据状态'] == '已通过'])
        if total_count > 0:
            pass_rate = approved_count / total_count * 100
        else:
            pass_rate = 0.0
        summary_data.append(['', ''])
        summary_data.append(['审批通过率', f"{pass_rate:.1f}%"])

        df_summary = pd.DataFrame(summary_data)

        # ========== 3. 获取组长-员工关系 ==========
        with get_db() as conn:
            cursor = conn.cursor(pymysql.cursors.DictCursor)
            cursor.execute('''
                SELECT 
                    l.u_id AS leader_id,
                    l.u_name AS leader_name,
                    e.u_id AS employee_id,
                    e.u_name AS employee_name
                FROM User l
                LEFT JOIN User e ON e.leader_uid = l.u_id
                WHERE l.u_role = 'leader'
                ORDER BY l.u_name, e.u_name
            ''')
            leader_employee_rows = cursor.fetchall()

        leader_emp_data = []
        for row in leader_employee_rows:
            leader_emp_data.append({
                '组长ID': row['leader_id'],
                '组长姓名': row['leader_name'],
                '员工ID': row['employee_id'] if row['employee_id'] else '',
                '员工姓名': row['employee_name'] if row['employee_name'] else ''
            })
        df_leader_emp = pd.DataFrame(leader_emp_data)

        # ========== 4. 写入 Excel ==========
        try:
            with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
                df_summary.to_excel(writer, sheet_name='统计汇总', index=False, header=False)
                df.to_excel(writer, sheet_name='申请明细', index=False)
                df_leader_emp.to_excel(writer, sheet_name='组长与员工', index=False)

                workbook = writer.book
                # 设置所有单元格样式（白色背景，黑色字体，居中）
                for sheet_name in workbook.sheetnames:
                    ws = workbook[sheet_name]
                    for row in ws.iter_rows():
                        for cell in row:
                            cell.fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")
                            cell.font = Font(color="000000")
                            cell.alignment = Alignment(horizontal='center', vertical='center')

            QMessageBox.information(self, "导出成功", f"统计报表已保存至：{file_path}")
        except Exception as e:
            QMessageBox.critical(self, "导出失败", f"导出 Excel 时出错：\n{str(e)}")
    def _build_reimburse_page(self):
        page = QWidget()
        root = QHBoxLayout(page)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(14)

        form_card = QFrame()
        form_card.setObjectName("FormCard")
        form_card.setFixedWidth(430)
        add_shadow(form_card)
        form_layout = QVBoxLayout(form_card)
        form_layout.setContentsMargins(22, 22, 22, 22)
        form_layout.setSpacing(14)

        title = QLabel("报销申请")
        title.setObjectName("SectionTitle")
        hint = QLabel("填写申请信息，可上传发票、凭证或截图；未确认时可先保存草稿。")
        hint.setObjectName("MutedText")
        hint.setWordWrap(True)
        form_layout.addWidget(title)
        form_layout.addWidget(hint)

        apply_form = QFormLayout()
        apply_form.setLabelAlignment(Qt.AlignLeft)
        apply_form.setVerticalSpacing(12)

        # ========== 账单查询字段 ==========
        # 账单类型
        self.bl_type_box = QComboBox()
        for key, name in BL_TYPE_NAMES.items():
            if key != "personal":
                self.bl_type_box.addItem(name, key)
        # 消费门店
        self.pl_box = QComboBox()
        self.pl_box.setEditable(True)  # 允许手动输入
        # 添加预设选项（可选）
        preset_places = ["XX酒楼", "商务酒店", "其他"]
        for name in preset_places:
            self.pl_box.addItem(name)
        self.pl_box.addItem("")
        # 支付方式
        self.py_box = QComboBox()
        for name in PAYMENT_METHODS:
            self.py_box.addItem(name, name)
        self.ctg_box = QComboBox()
        for name in CONSUMPTION_PURPOSES:
            self.ctg_box.addItem(name, name)
        # 消费时间
        self.bl_time_edit = QDateTimeEdit(QDateTime.currentDateTime())
        self.bl_time_edit.setDisplayFormat("yyyy-MM-dd HH:mm:ss")
        self.bl_time_edit.setCalendarPopup(True)
        self.bl_time_edit.setMinimumHeight(36)
        # 消费金额
        self.apply_amount_edit = QDoubleSpinBox()
        self.apply_amount_edit.setRange(0.01, 999999)
        self.apply_amount_edit.setDecimals(2)
        self.apply_amount_edit.setPrefix("¥ ")
        # 备注
        self.apply_rmk_edit = QTextEdit()
        self.apply_rmk_edit.setPlaceholderText("填写消费备注、明细说明")
        self.bl_name_edit = QLineEdit()
        self.bl_name_edit.setPlaceholderText("请输入账单名称，如：午餐、差旅费")

        # 表单布局完全对齐账单查询
        apply_form.addRow("账单类型", self.bl_type_box)
        apply_form.addRow("账单名称", self.bl_name_edit)
        apply_form.addRow("消费门店", self.pl_box)
        apply_form.addRow("支付方式", self.py_box)
        apply_form.addRow("消费目的", self.ctg_box)
        apply_form.addRow("消费时间", self.bl_time_edit)
        apply_form.addRow("报销金额", self.apply_amount_edit)
        apply_form.addRow("备注说明", self.apply_rmk_edit)

        form_layout.addLayout(apply_form)

        attachment_layout = QHBoxLayout()
        self.attachment_btn = QPushButton("选择文件")
        self.attachment_btn.setObjectName("SecondaryButton")
        self.attachment_btn.clicked.connect(self.select_attachment_files)
        self.attachment_label = QLabel("未选择文件")
        self.attachment_label.setObjectName("MutedText")
        attachment_layout.addWidget(QLabel("附件:"))
        attachment_layout.addWidget(self.attachment_btn)
        attachment_layout.addWidget(self.attachment_label)
        attachment_layout.addStretch()
        form_layout.addLayout(attachment_layout)

        action_buttons = QHBoxLayout()
        draft_btn = QPushButton("保存草稿")
        submit_btn = QPushButton("提交申请")
        clear_btn = QPushButton("清空")
        draft_btn.setObjectName("GhostButton")
        submit_btn.setObjectName("PrimaryButton")
        clear_btn.setObjectName("SecondaryButton")
        draft_btn.setMinimumHeight(42)
        submit_btn.setMinimumHeight(42)
        clear_btn.setMinimumHeight(42)
        draft_btn.clicked.connect(lambda checked=False: self.save_reimburse_action(3))
        submit_btn.clicked.connect(lambda checked=False: self.save_reimburse_action(0))
        clear_btn.clicked.connect(self.clear_reimburse_form)
        action_buttons.addWidget(draft_btn)
        action_buttons.addWidget(submit_btn)
        action_buttons.addWidget(clear_btn)
        form_layout.addLayout(action_buttons)
        form_layout.addStretch()

        # 核心修正：非普通员工直接隐藏整张报销申请表单卡片
        if self.role != "employee":
            form_card.hide()

        root.addWidget(form_card)

        data_area = QVBoxLayout()
        data_area.setSpacing(14)
        if self.role == "employee":
            self.apply_history_table = QTableWidget()
            history_card = QFrame()
            history_card.setObjectName("TableCard")
            add_shadow(history_card)
            history_layout = QVBoxLayout(history_card)
            history_layout.setContentsMargins(18, 18, 18, 18)
            history_layout.setSpacing(12)
            history_header = QHBoxLayout()
            hist_title = QLabel("我的报销草稿与记录")
            hist_title.setObjectName("SectionTitle")
            hist_tip = QLabel("双击草稿行可重新编辑")
            hist_tip.setObjectName("MutedText")
            history_header.addWidget(hist_title)
            history_header.addStretch()
            history_header.addWidget(hist_tip)
            history_layout.addLayout(history_header)

            self.apply_history_table.setColumnCount(7)
            self.apply_history_table.setHorizontalHeaderLabels(
                ["申请ID", "账单名称", "账单类型", "金额", "单据状态", "申请时间", "备注摘要"])
            self._style_table(self.apply_history_table, min_height=240)
            # 双击加载草稿
            self.apply_history_table.cellDoubleClicked.connect(self.load_apply_draft_from_table)
            history_layout.addWidget(self.apply_history_table)
            data_area.addWidget(history_card)
        if self.role in ("leader", "manager", "finance"):
            # ---------- 定义统一样式 ----------
            combo_style = """
                QComboBox {
                    background: #f8fafc;
                    border: 1px solid #d7e1ee;
                    border-radius: 10px;
                    padding: 5px;
                    color: #172033;
                }
                QComboBox::drop-down {
                    border: none;
                    background: transparent;
                }
                QComboBox QAbstractItemView {
                    background: white;
                    color: #172033;
                    selection-background-color: #dbeafe;
                    selection-color: #172033;
                    border: 1px solid #d7e1ee;
                }
            """

            date_style = """
                QDateEdit {
                    background: #f8fafc;
                    border: 1px solid #d7e1ee;
                    border-radius: 10px;
                    padding: 5px;
                    color: #172033;
                }
                QDateEdit::drop-down {
                    border: none;
                    background: transparent;
                }
                QDateEdit QCalendarWidget {
                    background: white;
                    color: #172033;
                }
            """
            # ---------------------------------

            filter_row = QHBoxLayout()
            filter_row.setSpacing(8)
            filter_row.addWidget(QLabel("筛选申请人:"))
            self.audit_employee_combo = QComboBox()
            self.audit_employee_combo.setMinimumWidth(150)
            self.audit_employee_combo.setStyleSheet(combo_style)  # 显式应用样式
            self.audit_employee_combo.currentIndexChanged.connect(self.refresh_data)
            filter_row.addWidget(self.audit_employee_combo)

            filter_row.addWidget(QLabel("申请时间从"))
            self.audit_date_start = QDateEdit()
            self.audit_date_start.setCalendarPopup(True)
            self.audit_date_start.setDate(QDate(2000, 1, 1))
            self.audit_date_start.setDisplayFormat("yyyy-MM-dd")
            self.audit_date_start.setStyleSheet(date_style)  # 显式应用样式
            self.audit_date_start.dateChanged.connect(self.refresh_data)
            filter_row.addWidget(self.audit_date_start)

            filter_row.addWidget(QLabel("至"))
            self.audit_date_end = QDateEdit()
            self.audit_date_end.setCalendarPopup(True)
            self.audit_date_end.setDate(QDate.currentDate())
            self.audit_date_end.setDisplayFormat("yyyy-MM-dd")
            self.audit_date_end.setStyleSheet(date_style)  # 显式应用样式
            self.audit_date_end.dateChanged.connect(self.refresh_data)
            filter_row.addWidget(self.audit_date_end)

            filter_row.addWidget(QLabel("单据状态:"))
            self.audit_status_combo = QComboBox()
            self.audit_status_combo.setMinimumWidth(120)
            self.audit_status_combo.setStyleSheet(combo_style)
            self.audit_status_combo.addItem("全部", "")
            for key, name in APPLY_STATE_NAMES.items():
                if key not in ("draft", "cancelled"):
                    self.audit_status_combo.addItem(name, key)
            self.audit_status_combo.currentIndexChanged.connect(self.refresh_data)
            filter_row.addWidget(self.audit_status_combo)

            filter_row.addStretch()
            filter_card = QFrame()
            filter_card.setStyleSheet("""
                QFrame {
                    background: #ffffff;
                    border: 1px solid #e3eaf3;
                    border-radius: 18px;
                    padding: 8px 16px;
                }
            """)
            add_shadow(filter_card, blur=18, y=5, color=(18, 31, 53, 24))
            filter_card.setLayout(filter_row)
            data_area.addWidget(filter_card)

            self.audit_card = QFrame()
            self.audit_card.setObjectName("AuditCard")
            add_shadow(self.audit_card, blur=18, y=5)
            audit_layout = QVBoxLayout(self.audit_card)
            audit_layout.setContentsMargins(18, 18, 18, 18)
            audit_layout.setSpacing(12)
            audit_title = QLabel("待审批报销")
            audit_title.setObjectName("SectionTitle")
            self.audit_table = QTableWidget()
            self.audit_table.setColumnCount(7)
            self.audit_table.setHorizontalHeaderLabels(
                ["申请ID", "申请人", "金额", "申请时间", "操作", "附件", "单据状态"])
            self._style_table(self.audit_table, min_height=260)
            audit_layout.addWidget(audit_title)
            audit_layout.addWidget(self.audit_table)
            data_area.addWidget(self.audit_card)

        root.addLayout(data_area, 1)
        return page

    def clear_reimburse_form(self):
        self.current_draft_id = None
        self.bl_type_box.setCurrentIndex(0)
        self.pl_box.setCurrentIndex(0)
        self.py_box.setCurrentIndex(0)
        self.ctg_box.setCurrentIndex(0)
        self.bl_time_edit.setDateTime(QDateTime.currentDateTime())
        self.apply_amount_edit.setValue(0.01)
        self.apply_rmk_edit.clear()
        self.bl_name_edit.clear()
    def select_attachment_files(self):
        """选择附件文件"""
        from PySide6.QtWidgets import QFileDialog
        files, _ = QFileDialog.getOpenFileNames(
            self, "选择附件", "", "所有文件 (*.*)"
        )
        if files:
            self.selected_apply_files = files  # 存储文件路径列表
            self.attachment_label.setText(f"已选择 {len(files)} 个文件")
        else:
            self.selected_apply_files = []
            self.attachment_label.setText("未选择文件")

    def upload_attachments(self, ap_id):
        """上传附件，并记录到数据库"""
        if not hasattr(self, 'selected_apply_files') or not self.selected_apply_files:
            return 0
        uploaded = 0
        # 创建申请ID专属目录
        ap_dir = os.path.join(self.attachments_dir, str(ap_id))
        os.makedirs(ap_dir, exist_ok=True)
        conn = get_db()
        cursor = conn.cursor()
        for file_path in self.selected_apply_files:
            if not os.path.exists(file_path):
                continue
            original_name = os.path.basename(file_path)
            # 生成唯一文件名
            ext = os.path.splitext(original_name)[1]
            new_name = f"{datetime.now().strftime('%Y%m%d%H%M%S%f')}_{original_name}"
            save_path = os.path.join(ap_dir, new_name)
            try:
                shutil.copy2(file_path, save_path)
                file_size = os.path.getsize(file_path)
                # 插入数据库
                cursor.execute("""
                    INSERT INTO Attachment (ap_id, file_name, file_path, file_size, uploaded_by)
                    VALUES (%s, %s, %s, %s, %s)
                """, (ap_id, original_name, save_path, file_size, self.user["u_id"]))
                conn.commit()
                uploaded += 1
            except Exception as e:
                print(f"上传附件 {file_path} 失败: {e}")
        cursor.close()
        conn.close()
        # 清空选择列表
        self.selected_apply_files = []
        self.attachment_label.setText("未选择文件")
        return uploaded
    def load_apply_draft_from_table(self, row, col):
        # 双击草稿行加载数据到表单
        rows = query_user_AP(self.user["u_id"])
        if row >= len(rows):
            return
        data = rows[row]
        # 仅草稿允许编辑
        if data["ap_audit_step"] != "draft":
            QMessageBox.information(self, "提示", "仅草稿单据可编辑")
            return
        self.current_draft_id = data["ap_id"]
        self.bl_name_edit.setEnabled(True)
        self.bl_type_box.setEnabled(True)
        pl_name = data.get("pl_name", "")
        self.pl_box.setEditText(pl_name)
        current_py_name = data["py_name"]
        self.bl_time_edit.setEnabled(True)
        self.apply_amount_edit.setEnabled(True)
        self.apply_rmk_edit.setEnabled(True)
        # 金额回填
        self.apply_amount_edit.setValue(float(data["ap_amt"]))
        # 账单类型下拉匹配
        type_key = data["bl_type"]
        idx = self.bl_type_box.findData(type_key)
        if idx >= 0:
            self.bl_type_box.setCurrentIndex(idx)
        # 支付py_id匹配
        idx = self.py_box.findData(current_py_name)
        if idx >= 0:
            self.py_box.setCurrentIndex(idx)
        current_ctg_name = data.get("ctg_name", "")
        idx = self.ctg_box.findData(current_ctg_name)
        if idx >= 0:
            self.ctg_box.setCurrentIndex(idx)
        from PySide6.QtCore import QDateTime
        dt_obj = QDateTime.fromString(str(data["bl_time"]), "yyyy-MM-dd HH:mm:ss")
        self.bl_time_edit.setDateTime(dt_obj)
        self.apply_rmk_edit.setPlainText(data.get("bl_rmk", ""))
        self.bl_name_edit.setText(data.get("bl_name", ""))

    def save_reimburse_action(self, state):
        amount = self.apply_amount_edit.value()
        bl_type_key = self.bl_type_box.currentData()
        pl_name = self.pl_box.currentText().strip()
        if not pl_name:
            QMessageBox.warning(self, "提示", "请填写消费门店")
            return
        py_name = self.py_box.currentData()
        ctg_name = self.ctg_box.currentData()
        bl_time_str = self.bl_time_edit.dateTime().toString("yyyy-MM-dd HH:mm:ss")
        rmk = self.apply_rmk_edit.toPlainText().strip()
        bl_name = self.bl_name_edit.text().strip()

        if amount <= 0:
            QMessageBox.warning(self, "无法保存", "报销金额必须大于 0。")
            self.apply_amount_edit.setFocus()
            return

        try:
            aid = None
            if self.current_draft_id:
                update_AP(self.current_draft_id, amount, "draft", bl_type_key, pl_name, py_name,
                          bl_time_str, rmk, bl_name, ctg_name)
                aid = self.current_draft_id
            else:
                aid = add_AP(amount, self.user["u_id"], self.user["u_id"], bl_type_key, pl_name, py_name,
                             bl_time_str, rmk, bl_name, ctg_name, "draft")

            if state == 3:
                self.current_draft_id = aid
                self.upload_attachments(aid)
                QMessageBox.information(self, "已保存", "报销草稿已保存。")
            else:
                step = "pending_first"
                if amount < self.AMOUNT_THRESHOLD:
                    audit_uid = get_staff_leader_uid(self.user["u_id"])
                    if audit_uid is None:
                        QMessageBox.warning(self, "提交失败", "未匹配到对应的初审组长，请联系管理员补全账号配置")
                        return
                    update_sql = "UPDATE Application SET first_audit_uid=%s, ap_audit_step=%s WHERE ap_id=%s"
                    update_params = (audit_uid, step, aid)
                else:
                    update_sql = "UPDATE Application SET first_audit_uid=NULL, ap_audit_step=%s WHERE ap_id=%s"
                    update_params = (step, aid)

                with get_db() as conn:
                    cursor = conn.cursor()
                    cursor.execute(update_sql, update_params)
                    conn.commit()
                self.upload_attachments(aid)
                QMessageBox.information(self, "已提交", "报销申请已提交，等待初审人员审核。")
                self.clear_reimburse_form()
                from PySide6.QtCore import QTimer
                QTimer.singleShot(150, self.refresh_data)
        except Exception as exc:
            QMessageBox.critical(self, "保存失败", f"报销申请没有保存成功：\n{exc}")
    def switch_section(self, section):
        for name, btn in self.nav_buttons.items():
            btn.setObjectName("NavItemActive" if name == section else "NavItem")
            btn.style().unpolish(btn)
            btn.style().polish(btn)

        title_map = {
            "主页面": ("主页面", "查看消费概览，快速进入账单查询、报销审批和图表分析"),
            "账单查询": ("账单查询", "筛选、浏览个人全部消费账单明细数据"),
            "报销审批": ("", ""),
            "查看图表": ("查看图表", "通过折线图、柱状图和消费数据生成可视化图表"),
        }
        # 根据角色替换报销板块标题、副标题
        if self.role == "employee":
            title_map["报销审批"] = ("报销审批", "填写报销申请、保存草稿并提交自己的报销单据")
        else:
            title_map["报销审批"] = ("审批报销单", "审核下属提交上来的报销单据，执行通过/驳回操作")
        title, subtitle = title_map.get(section, title_map["主页面"])
        # 如果是主页面且存在企业电话，则在副标题后追加
        if section == "主页面" and self.enterprise_phone:
            subtitle += f"  |  企业电话：{self.enterprise_phone}"
        self.page_title.setText(title)
        self.page_sub.setText(subtitle)
        show_home = section == "主页面"
        show_workspace = section == "账单查询"
        show_reimburse = section == "报销审批"
        show_stats = section == "查看图表"
        self.home_page.setVisible(show_home)
        self.workspace_widget.setVisible(show_workspace)
        self.reimburse_page.setVisible(show_reimburse)
        self.stats_page.setVisible(show_stats)
        if section != "资金管理":
            self.fund_page.hide()
        if section == "主页面":
            self.refresh_data()
            self.home_page.setFocus()
        elif section == "账单录入":
            self.money_edit.setFocus()
        elif section == "报销审批":
            self.refresh_data()
            self.bl_type_box.setFocus()
        elif section == "查看图表":
            self.refresh_data()
            self.stats_page.setFocus()
        elif section == "资金管理":  # ✅ 新增
            self.fund_page.show()
            self.load_fund_data()

    def load_base_data(self):
        if hasattr(self, "store_data"):
            return
        self.store_data = []

    def load_employees(self):
        if not hasattr(self, 'employee_combo'):
            return
        self.employee_combo.clear()
        with get_db() as conn:
            cursor = conn.cursor(pymysql.cursors.DictCursor)
            cursor.execute("""
                SELECT u_id, u_name FROM User
                WHERE leader_uid = %s
                ORDER BY u_name
            """, (self.user["u_id"],))
            users = cursor.fetchall()
            if not users:
                self.employee_combo.addItem("无员工", None)
                self.employee_combo.setEnabled(False)
            else:
                self.employee_combo.setEnabled(True)
                self.employee_combo.addItem("全部", -1)
                for u in users:
                    self.employee_combo.addItem(u["u_name"], u["u_id"])
                self.employee_combo.setCurrentIndex(0)

    def load_audit_employees(self):
        """为审批页面加载员工列表"""
        if not hasattr(self, 'audit_employee_combo'):
            return
        self.audit_employee_combo.clear()
        self.audit_employee_combo.addItem("全部", None)
        with get_db() as conn:
            cursor = conn.cursor(pymysql.cursors.DictCursor)
            if self.role == "leader":
                cursor.execute("""
                    SELECT u_id, u_name FROM User
                    WHERE leader_uid = %s
                    ORDER BY u_name
                """, (self.user["u_id"],))
            elif self.role in ("manager", "finance"):
                cursor.execute("""
                    SELECT u_id, u_name FROM User
                    ORDER BY u_name
                """)
            else:
                return
            users = cursor.fetchall()
            for u in users:
                self.audit_employee_combo.addItem(u["u_name"], u["u_id"])
            # 默认选中“全部”
            self.audit_employee_combo.setCurrentIndex(0)
    def _build_stat_card(self, label, value, note, accent_name):
        card = QFrame()
        card.setObjectName("StatCard")
        card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        add_shadow(card, blur=16, y=4, color=(18, 31, 53, 22))
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 16, 18, 16)
        label_text = QLabel(label)
        label_text.setObjectName(accent_name)
        value_label = QLabel(value)
        value_label.setObjectName("StatValue")
        note_text = QLabel(note)
        note_text.setObjectName("MutedText")
        layout.addWidget(label_text)
        layout.addWidget(value_label)
        layout.addWidget(note_text)
        return card, value_label

    def _style_table(self, table, min_height=420):
        table.setAlternatingRowColors(True)
        table.setShowGrid(False)
        table.verticalHeader().setVisible(False)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        table.horizontalHeader().setMinimumHeight(42)
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.setMinimumHeight(min_height)

    def get_py_name(self, py_name):
        return py_name

    def get_bl_text(self, bl_key):
        return BL_TYPE_NAMES.get(bl_key, "未知类型")

    def get_pl_name(self, pl_name):
        pl_dict = {item["pl_name"]: item["pl_name"] for item in self.store_data}
        return pl_dict.get(pl_name, "未知门店")


    def format_money(self, val):
        num = float(val or 0)
        return f"￥{num:.2f}"

    def format_datetime(self, dt):
        if dt:
            return dt.strftime("%Y.%m.%d %H:%M")
        return ""
    def format_rmk(self, rmk, limit=12):
        if not rmk:
            return "空备注"
        text = str(rmk)
        return text[:limit] + "…" if len(text) > limit else text
    def _top_items(self, mapping, limit=6):
        items = sorted(mapping.items(), key=lambda x: x[1], reverse=True)
        if len(items) <= limit:
            return items
        top = items[:limit - 1]
        other = sum(v for _, v in items[limit - 1:])
        top.append(("其他", other))
        return top

    def _update_charts(self, ap_list):
        daily = {}
        category = {}
        pay_way = {}
        for item in ap_list:
            amount = float(item["ap_amt"] or 0)
            date_key = str(item["bl_time"])
            ct_name = item.get("ctg_name") or "其他"
            py_name = item.get("py_name", "未知支付")
            daily[date_key] = daily.get(date_key, 0) + amount
            category[ct_name] = category.get(ct_name, 0) + amount
            pay_way[py_name] = pay_way.get(py_name, 0) + amount
        self.line_chart.set_data(sorted(daily.items(), key=lambda x: x[0]))
        self.pie_chart.set_data(self._top_items(category))
        self.bar_chart.set_data(self._top_items(pay_way))

    def audit_pass(self, aid):
        if self.role not in ("leader", "manager", "finance"):
            QMessageBox.warning(self, "权限不足", "仅项目组长、部门主管、财务经理可处理审批！")
            return

        with get_db() as conn:
            cursor = conn.cursor(pymysql.cursors.DictCursor)
            cursor.execute("SELECT ap_audit_step FROM Application WHERE ap_id=%s", (aid,))
            row = cursor.fetchone()
            current_step = row["ap_audit_step"]

        if current_step == "pending_first":
            ar_opn, ok = self.get_opinion("初审意见", "请输入初审意见（可为空）：")
            if not ok:
                return
            if not ar_opn:
                ar_opn = "初审通过"
            new_step = "pending_second"
            with get_db() as conn:
                cursor = conn.cursor()
                cursor.execute("UPDATE Application SET ap_audit_step=%s WHERE ap_id=%s", (new_step, aid))
                conn.commit()
            with get_db() as conn:
                cursor = conn.cursor(pymysql.cursors.DictCursor)
                cursor.execute("SELECT u_prop FROM Application WHERE ap_id=%s", (aid,))
                uid = cursor.fetchone()["u_prop"]
                cursor.execute("SELECT dept_id FROM User WHERE u_id=%s", (uid,))
                dept = cursor.fetchone()
                if dept and dept["dept_id"]:
                    bud = get_BUD_by_dept_id(dept["dept_id"])
                    bud_id = bud["bud_id"] if bud else 1
                else:
                    bud_id = 1
            add_AR(ap_id=aid, u_aud=self.user["u_id"], bud_id=bud_id, ar_opn=ar_opn, ar_res="approved")
            QMessageBox.information(self, "审批完成", "初审通过，已转交终审")
            self.refresh_data()
            return

        elif current_step == "pending_second":
            ar_opn, ok = self.get_opinion("终审意见", "请输入终审意见（可为空）：")
            if not ok:
                return
            if not ar_opn:
                ar_opn = "终审通过"
            new_step = "approved"
            with get_db() as conn:
                cursor = conn.cursor(pymysql.cursors.DictCursor)
                # 获取申请详情和申请人部门
                cursor.execute(
                    "SELECT u_prop, ap_amt, bl_type, pl_name, py_name, bl_time, bl_rmk, ctg_name FROM Application WHERE ap_id=%s",
                    (aid,))
                ap_data = cursor.fetchone()
                cursor.execute("SELECT dept_id FROM User WHERE u_id=%s", (ap_data["u_prop"],))
                cursor.execute("SELECT dept_id, leader_uid FROM User WHERE u_id=%s", (ap_data["u_prop"],))
                user = cursor.fetchone()
                if not user:
                    QMessageBox.warning(self, "错误", "申请人信息不存在")
                    return
                dept_id = user["dept_id"]
                if dept_id is None:
                    # 尝试通过组长获取部门
                    leader_uid = user["leader_uid"]
                    if leader_uid is not None:
                        cursor.execute("SELECT dept_id FROM User WHERE u_id=%s", (leader_uid,))
                        leader = cursor.fetchone()
                        if leader and leader["dept_id"] is not None:
                            dept_id = leader["dept_id"]
                            cursor.execute("UPDATE User SET dept_id=%s WHERE u_id=%s", (dept_id, ap_data["u_prop"]))
                            conn.commit()
                    if dept_id is None:
                        QMessageBox.warning(self, "错误", "申请人及其组长均未分配部门，请先完善部门信息")
                        return
                bud = get_BUD_by_dept_id(dept_id)
                if not bud:
                    QMessageBox.warning(self, "错误", "申请人所在部门无预算，请联系管理员")
                    return
                bud_id = bud["bud_id"]
                ap_amt = ap_data["ap_amt"]

                # 扣减部门剩余
                cursor.execute("UPDATE Budget SET bud_remain = bud_remain - %s WHERE dept_id=%s", (ap_amt, dept_id))
                # 更新申请状态
                cursor.execute("UPDATE Application SET ap_audit_step=%s, second_audit_uid=%s WHERE ap_id=%s",
                               (new_step, self.user["u_id"], aid))
                conn.commit()

                # 预警检查
                cursor.execute("SELECT bud_remain, bud_warn FROM Budget WHERE dept_id=%s", (dept_id,))
                new_remain, warn = cursor.fetchone().values()
                if new_remain < warn:
                    cursor.execute("SELECT dept_name FROM Department WHERE dept_id=%s", (dept_id,))
                    dept_name = cursor.fetchone()["dept_name"]
                    QMessageBox.warning(self, "预算预警",
                                        f"部门 {dept_name} 剩余预算 ¥{new_remain:.2f} 已低于预警阈值 ¥{warn:.2f}，请关注！")

                # 生成账单
                add_BL(
                    bl_time=str(ap_data["bl_time"]),
                    bl_amt=float(ap_data["ap_amt"]),
                    bl_type=ap_data["bl_type"],
                    bl_rmk=f"报销单号{aid}审批完成自动生成账单：{ap_data['bl_rmk']}",
                    ap_id=aid,
                    pl_name=ap_data["pl_name"],
                    py_name=ap_data["py_name"],
                    ctg_name=ap_data["ctg_name"]
                )
                # 增加申请人资金
                update_user_balance(
                    user_id=ap_data['u_prop'],
                    amount=float(ap_data['ap_amt']),
                    trans_type='approval',
                    related_ap_id=aid,
                    description=f'报销审批通过，单号{aid}'
                )
                # 记录审批
                add_AR(ap_id=aid, u_aud=self.user["u_id"], bud_id=bud_id, ar_opn=ar_opn, ar_res="approved")
                cursor.execute("SELECT first_audit_uid FROM Application WHERE ap_id=%s", (aid,))
                row = cursor.fetchone()
                first_auditor = row["first_audit_uid"] if row else None
                # 删除可能已存在的旧快照（防止重复写入）
                cursor.execute("DELETE FROM ApprovalFlow WHERE ap_id=%s", (aid,))
                # 插入当前审批人快照
                cursor.execute("""
                    INSERT INTO ApprovalFlow (ap_id, first_auditor_uid, second_auditor_uid)
                    VALUES (%s, %s, %s)
                """, (aid, first_auditor, self.user["u_id"]))
                conn.commit()
            QMessageBox.information(self, "审批完成", "终审通过，审核流程已归档")
            self.refresh_data()
            return
        else:
            QMessageBox.information(self, "提示", "该单据无需再审批")
            return

    def audit_reject(self, aid):
        if self.role not in ("leader", "manager", "finance"):
            QMessageBox.warning(self, "权限不足", "仅项目组长、部门主管、财务经理可处理审批！")
            return
        ar_opn, ok = self.get_opinion("驳回意见", "请输入驳回理由（可为空）：")
        if not ok:
            return
        if not ar_opn:
            ar_opn = "审批驳回"
        # 获取预算ID
        with get_db() as conn:
            cursor = conn.cursor(pymysql.cursors.DictCursor)
            cursor.execute("SELECT u_prop FROM Application WHERE ap_id=%s", (aid,))
            uid = cursor.fetchone()["u_prop"]
            cursor.execute("SELECT dept_id FROM User WHERE u_id=%s", (uid,))
            dept = cursor.fetchone()
            if dept and dept["dept_id"]:
                bud = get_BUD_by_dept_id(dept["dept_id"])
                bud_id = bud["bud_id"] if bud else 1
            else:
                bud_id = 1
        add_AR(ap_id=aid, u_aud=self.user["u_id"], bud_id=bud_id, ar_opn=ar_opn, ar_res="rejected")
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE Application SET ap_audit_step='rejected' WHERE ap_id=%s", (aid,))
            conn.commit()
        QMessageBox.information(self, "审批完成", "单据已驳回")
        self.refresh_data()

# ===================== 程序入口 =====================
if __name__ == "__main__":
    # 依赖安装：pip install pymysql pyside6 bcrypt
    init_db()
    app = QApplication(sys.argv)
    set_app_style(app)
    login = LoginDialog()
    if login.exec() == QDialog.Accepted:
        win = BillMainWin(login.user)
        win.showMaximized()
        sys.exit(app.exec())
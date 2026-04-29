namespace WiiBalanceWalker
{
    partial class FormMain
    {
        /// <summary>
        /// Required designer variable.
        /// </summary>
        private System.ComponentModel.IContainer components = null;

        /// <summary>
        /// Clean up any resources being used.
        /// </summary>
        /// <param name="disposing">true if managed resources should be disposed; otherwise, false.</param>
        protected override void Dispose(bool disposing)
        {
            if (disposing && (components != null))
            {
                components.Dispose();
            }
            base.Dispose(disposing);
        }

        #region Windows Form Designer generated code

        /// <summary>
        /// Required method for Designer support - do not modify
        /// the contents of this method with the code editor.
        /// </summary>
        private void InitializeComponent()
        {
            this.components = new System.ComponentModel.Container();
            System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(FormMain));
            this.label_rwWT = new System.Windows.Forms.Label();
            this.button_Connect = new System.Windows.Forms.Button();
            this.groupBox_RawWeight = new System.Windows.Forms.GroupBox();
            this.label_rwBR = new System.Windows.Forms.Label();
            this.label_rwBL = new System.Windows.Forms.Label();
            this.label_rwTR = new System.Windows.Forms.Label();
            this.label_rwTL = new System.Windows.Forms.Label();
            this.groupBox_OffsetWeight = new System.Windows.Forms.GroupBox();
            this.label_owWT = new System.Windows.Forms.Label();
            this.label_owTL = new System.Windows.Forms.Label();
            this.label_owTR = new System.Windows.Forms.Label();
            this.label_owBL = new System.Windows.Forms.Label();
            this.label_owBR = new System.Windows.Forms.Label();
            this.groupBox_General = new System.Windows.Forms.GroupBox();
            this.zeroout = new System.Windows.Forms.Button();
            this.button_SetCenterOffset = new System.Windows.Forms.Button();
            this.button_ResetDefaults = new System.Windows.Forms.Button();
            this.button_BluetoothAddDevice = new System.Windows.Forms.Button();
            this.checkBox_SendCGtoXY = new System.Windows.Forms.CheckBox();
            this.groupBox_BalanceRatioTriggers = new System.Windows.Forms.GroupBox();
            this.numericUpDown_TMFB = new System.Windows.Forms.NumericUpDown();
            this.numericUpDown_TMLR = new System.Windows.Forms.NumericUpDown();
            this.numericUpDown_TFB = new System.Windows.Forms.NumericUpDown();
            this.numericUpDown_TLR = new System.Windows.Forms.NumericUpDown();
            this.label_TMFB = new System.Windows.Forms.Label();
            this.label_TMLR = new System.Windows.Forms.Label();
            this.label_TFB = new System.Windows.Forms.Label();
            this.label_TLR = new System.Windows.Forms.Label();
            this.label_Status = new System.Windows.Forms.Label();
            this.groupBox_Actions = new System.Windows.Forms.GroupBox();
            this.checkBox_DisableActions = new System.Windows.Forms.CheckBox();
            this.numericUpDown_ADR = new System.Windows.Forms.NumericUpDown();
            this.numericUpDown_ADL = new System.Windows.Forms.NumericUpDown();
            this.numericUpDown_AJ = new System.Windows.Forms.NumericUpDown();
            this.numericUpDown_AM = new System.Windows.Forms.NumericUpDown();
            this.numericUpDown_AB = new System.Windows.Forms.NumericUpDown();
            this.numericUpDown_AF = new System.Windows.Forms.NumericUpDown();
            this.comboBox_ADR = new System.Windows.Forms.ComboBox();
            this.comboBox_AJ = new System.Windows.Forms.ComboBox();
            this.comboBox_ADL = new System.Windows.Forms.ComboBox();
            this.label_ActionJump = new System.Windows.Forms.Label();
            this.label_ActionDiagonalRight = new System.Windows.Forms.Label();
            this.label_ActionDiagonalLeft = new System.Windows.Forms.Label();
            this.label_ActionModifier = new System.Windows.Forms.Label();
            this.label_ActionBackward = new System.Windows.Forms.Label();
            this.label_ActionForward = new System.Windows.Forms.Label();
            this.label_ActionRight = new System.Windows.Forms.Label();
            this.label_ActionLeft = new System.Windows.Forms.Label();
            this.numericUpDown_AR = new System.Windows.Forms.NumericUpDown();
            this.numericUpDown_AL = new System.Windows.Forms.NumericUpDown();
            this.comboBox_AM = new System.Windows.Forms.ComboBox();
            this.comboBox_AF = new System.Windows.Forms.ComboBox();
            this.comboBox_AB = new System.Windows.Forms.ComboBox();
            this.comboBox_AR = new System.Windows.Forms.ComboBox();
            this.comboBox_AL = new System.Windows.Forms.ComboBox();
            this.checkBox_EnableJoystick = new System.Windows.Forms.CheckBox();
            this.consoleBox = new System.Windows.Forms.TextBox();
            this.checkBox_Send4LoadSensors = new System.Windows.Forms.CheckBox();
            this.groupBox_vJoy_output = new System.Windows.Forms.GroupBox();
            this.checkBox_ShowValuesInConsole = new System.Windows.Forms.CheckBox();
            this.label1 = new System.Windows.Forms.Label();
            this.VJoyIDUpDown = new System.Windows.Forms.NumericUpDown();
            this.toolTip1 = new System.Windows.Forms.ToolTip(this.components);
            this.checkBox_StartupAutoConnect = new System.Windows.Forms.CheckBox();
            this.backgroundWorker1 = new System.ComponentModel.BackgroundWorker();
            this.startupOptions = new System.Windows.Forms.GroupBox();
            this.checkBox_StartMinimized = new System.Windows.Forms.CheckBox();
            this.checkBox_AutoTare = new System.Windows.Forms.CheckBox();
            this.button6 = new System.Windows.Forms.Button();
            this.button2 = new System.Windows.Forms.Button();
            this.button1 = new System.Windows.Forms.Button();
            this.timer1 = new System.Windows.Forms.Timer(this.components);
            this.timer2 = new System.Windows.Forms.Timer(this.components);
            this.serialPort1 = new System.IO.Ports.SerialPort(this.components);
            this.timer3 = new System.Windows.Forms.Timer(this.components);
            this.button4 = new System.Windows.Forms.Button();
            this.button3 = new System.Windows.Forms.Button();
            this.button5 = new System.Windows.Forms.Button();
            this.panel1 = new System.Windows.Forms.Panel();
            this.button7 = new System.Windows.Forms.Button();
            this.button8 = new System.Windows.Forms.Button();
            this.pictureBox1 = new System.Windows.Forms.PictureBox();
            this.timer4 = new System.Windows.Forms.Timer(this.components);
            this.pictureBox2 = new System.Windows.Forms.PictureBox();
            this.label_brY = new System.Windows.Forms.Label();
            this.label_brDL = new System.Windows.Forms.Label();
            this.label_brDR = new System.Windows.Forms.Label();
            this.label_brX = new System.Windows.Forms.Label();
            this.label_brDF = new System.Windows.Forms.Label();
            this.textBox1 = new System.Windows.Forms.TextBox();
            this.textBox2 = new System.Windows.Forms.TextBox();
            this.groupBox_BalanceRatio = new System.Windows.Forms.GroupBox();
            this.label_owrBR = new System.Windows.Forms.Label();
            this.label_owrBL = new System.Windows.Forms.Label();
            this.label_owrTR = new System.Windows.Forms.Label();
            this.label_owrTL = new System.Windows.Forms.Label();
            this.groupBox_OffsetWeightRatio = new System.Windows.Forms.GroupBox();
            this.groupBox_RawWeight.SuspendLayout();
            this.groupBox_OffsetWeight.SuspendLayout();
            this.groupBox_General.SuspendLayout();
            this.groupBox_BalanceRatioTriggers.SuspendLayout();
            ((System.ComponentModel.ISupportInitialize)(this.numericUpDown_TMFB)).BeginInit();
            ((System.ComponentModel.ISupportInitialize)(this.numericUpDown_TMLR)).BeginInit();
            ((System.ComponentModel.ISupportInitialize)(this.numericUpDown_TFB)).BeginInit();
            ((System.ComponentModel.ISupportInitialize)(this.numericUpDown_TLR)).BeginInit();
            this.groupBox_Actions.SuspendLayout();
            ((System.ComponentModel.ISupportInitialize)(this.numericUpDown_ADR)).BeginInit();
            ((System.ComponentModel.ISupportInitialize)(this.numericUpDown_ADL)).BeginInit();
            ((System.ComponentModel.ISupportInitialize)(this.numericUpDown_AJ)).BeginInit();
            ((System.ComponentModel.ISupportInitialize)(this.numericUpDown_AM)).BeginInit();
            ((System.ComponentModel.ISupportInitialize)(this.numericUpDown_AB)).BeginInit();
            ((System.ComponentModel.ISupportInitialize)(this.numericUpDown_AF)).BeginInit();
            ((System.ComponentModel.ISupportInitialize)(this.numericUpDown_AR)).BeginInit();
            ((System.ComponentModel.ISupportInitialize)(this.numericUpDown_AL)).BeginInit();
            this.groupBox_vJoy_output.SuspendLayout();
            ((System.ComponentModel.ISupportInitialize)(this.VJoyIDUpDown)).BeginInit();
            this.startupOptions.SuspendLayout();
            this.panel1.SuspendLayout();
            ((System.ComponentModel.ISupportInitialize)(this.pictureBox1)).BeginInit();
            ((System.ComponentModel.ISupportInitialize)(this.pictureBox2)).BeginInit();
            this.groupBox_BalanceRatio.SuspendLayout();
            this.groupBox_OffsetWeightRatio.SuspendLayout();
            this.SuspendLayout();
            // 
            // label_rwWT
            // 
            this.label_rwWT.AutoSize = true;
            this.label_rwWT.Location = new System.Drawing.Point(84, 174);
            this.label_rwWT.Margin = new System.Windows.Forms.Padding(4, 0, 4, 0);
            this.label_rwWT.Name = "label_rwWT";
            this.label_rwWT.Size = new System.Drawing.Size(29, 20);
            this.label_rwWT.TabIndex = 0;
            this.label_rwWT.Text = "WT";
            // 
            // button_Connect
            // 
            this.button_Connect.Location = new System.Drawing.Point(232, 126);
            this.button_Connect.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.button_Connect.Name = "button_Connect";
            this.button_Connect.Size = new System.Drawing.Size(244, 74);
            this.button_Connect.TabIndex = 0;
            this.button_Connect.Text = "Подключиться Wii Balance Board";
            this.button_Connect.UseVisualStyleBackColor = true;
            this.button_Connect.Click += new System.EventHandler(this.button_Connect_Click);
            // 
            // groupBox_RawWeight
            // 
            this.groupBox_RawWeight.Controls.Add(this.label_rwBR);
            this.groupBox_RawWeight.Controls.Add(this.label_rwBL);
            this.groupBox_RawWeight.Controls.Add(this.label_rwTR);
            this.groupBox_RawWeight.Controls.Add(this.label_rwTL);
            this.groupBox_RawWeight.Controls.Add(this.label_rwWT);
            this.groupBox_RawWeight.Location = new System.Drawing.Point(13, 68);
            this.groupBox_RawWeight.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.groupBox_RawWeight.Name = "groupBox_RawWeight";
            this.groupBox_RawWeight.Padding = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.groupBox_RawWeight.Size = new System.Drawing.Size(200, 214);
            this.groupBox_RawWeight.TabIndex = 3;
            this.groupBox_RawWeight.TabStop = false;
            this.groupBox_RawWeight.Text = "Сырые данные";
            // 
            // label_rwBR
            // 
            this.label_rwBR.AutoSize = true;
            this.label_rwBR.Location = new System.Drawing.Point(135, 117);
            this.label_rwBR.Margin = new System.Windows.Forms.Padding(4, 0, 4, 0);
            this.label_rwBR.Name = "label_rwBR";
            this.label_rwBR.Size = new System.Drawing.Size(27, 20);
            this.label_rwBR.TabIndex = 0;
            this.label_rwBR.Text = "BR";
            // 
            // label_rwBL
            // 
            this.label_rwBL.AutoSize = true;
            this.label_rwBL.Location = new System.Drawing.Point(34, 117);
            this.label_rwBL.Margin = new System.Windows.Forms.Padding(4, 0, 4, 0);
            this.label_rwBL.Name = "label_rwBL";
            this.label_rwBL.Size = new System.Drawing.Size(24, 20);
            this.label_rwBL.TabIndex = 0;
            this.label_rwBL.Text = "BL";
            // 
            // label_rwTR
            // 
            this.label_rwTR.AutoSize = true;
            this.label_rwTR.Location = new System.Drawing.Point(135, 49);
            this.label_rwTR.Margin = new System.Windows.Forms.Padding(4, 0, 4, 0);
            this.label_rwTR.Name = "label_rwTR";
            this.label_rwTR.Size = new System.Drawing.Size(25, 20);
            this.label_rwTR.TabIndex = 0;
            this.label_rwTR.Text = "TR";
            // 
            // label_rwTL
            // 
            this.label_rwTL.AutoSize = true;
            this.label_rwTL.Location = new System.Drawing.Point(34, 49);
            this.label_rwTL.Margin = new System.Windows.Forms.Padding(4, 0, 4, 0);
            this.label_rwTL.Name = "label_rwTL";
            this.label_rwTL.Size = new System.Drawing.Size(22, 20);
            this.label_rwTL.TabIndex = 0;
            this.label_rwTL.Text = "TL";
            // 
            // groupBox_OffsetWeight
            // 
            this.groupBox_OffsetWeight.Controls.Add(this.label_owWT);
            this.groupBox_OffsetWeight.Controls.Add(this.label_owTL);
            this.groupBox_OffsetWeight.Controls.Add(this.label_owTR);
            this.groupBox_OffsetWeight.Controls.Add(this.label_owBL);
            this.groupBox_OffsetWeight.Controls.Add(this.label_owBR);
            this.groupBox_OffsetWeight.Location = new System.Drawing.Point(221, 68);
            this.groupBox_OffsetWeight.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.groupBox_OffsetWeight.Name = "groupBox_OffsetWeight";
            this.groupBox_OffsetWeight.Padding = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.groupBox_OffsetWeight.Size = new System.Drawing.Size(200, 214);
            this.groupBox_OffsetWeight.TabIndex = 4;
            this.groupBox_OffsetWeight.TabStop = false;
            this.groupBox_OffsetWeight.Text = "Отфильтрованные данные";
            // 
            // label_owWT
            // 
            this.label_owWT.AutoSize = true;
            this.label_owWT.Location = new System.Drawing.Point(84, 174);
            this.label_owWT.Margin = new System.Windows.Forms.Padding(4, 0, 4, 0);
            this.label_owWT.Name = "label_owWT";
            this.label_owWT.Size = new System.Drawing.Size(29, 20);
            this.label_owWT.TabIndex = 1;
            this.label_owWT.Text = "WT";
            // 
            // label_owTL
            // 
            this.label_owTL.AutoSize = true;
            this.label_owTL.Location = new System.Drawing.Point(34, 49);
            this.label_owTL.Margin = new System.Windows.Forms.Padding(4, 0, 4, 0);
            this.label_owTL.Name = "label_owTL";
            this.label_owTL.Size = new System.Drawing.Size(22, 20);
            this.label_owTL.TabIndex = 0;
            this.label_owTL.Text = "TL";
            // 
            // label_owTR
            // 
            this.label_owTR.AutoSize = true;
            this.label_owTR.Location = new System.Drawing.Point(135, 49);
            this.label_owTR.Margin = new System.Windows.Forms.Padding(4, 0, 4, 0);
            this.label_owTR.Name = "label_owTR";
            this.label_owTR.Size = new System.Drawing.Size(25, 20);
            this.label_owTR.TabIndex = 0;
            this.label_owTR.Text = "TR";
            // 
            // label_owBL
            // 
            this.label_owBL.AutoSize = true;
            this.label_owBL.Location = new System.Drawing.Point(34, 117);
            this.label_owBL.Margin = new System.Windows.Forms.Padding(4, 0, 4, 0);
            this.label_owBL.Name = "label_owBL";
            this.label_owBL.Size = new System.Drawing.Size(24, 20);
            this.label_owBL.TabIndex = 0;
            this.label_owBL.Text = "BL";
            // 
            // label_owBR
            // 
            this.label_owBR.AutoSize = true;
            this.label_owBR.Location = new System.Drawing.Point(135, 117);
            this.label_owBR.Margin = new System.Windows.Forms.Padding(4, 0, 4, 0);
            this.label_owBR.Name = "label_owBR";
            this.label_owBR.Size = new System.Drawing.Size(27, 20);
            this.label_owBR.TabIndex = 0;
            this.label_owBR.Text = "BR";
            // 
            // groupBox_General
            // 
            this.groupBox_General.Controls.Add(this.zeroout);
            this.groupBox_General.Controls.Add(this.button_SetCenterOffset);
            this.groupBox_General.Controls.Add(this.button_ResetDefaults);
            this.groupBox_General.Controls.Add(this.button_BluetoothAddDevice);
            this.groupBox_General.Controls.Add(this.button_Connect);
            this.groupBox_General.Location = new System.Drawing.Point(13, 292);
            this.groupBox_General.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.groupBox_General.Name = "groupBox_General";
            this.groupBox_General.Padding = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.groupBox_General.Size = new System.Drawing.Size(498, 209);
            this.groupBox_General.TabIndex = 0;
            this.groupBox_General.TabStop = false;
            this.groupBox_General.Text = "Настройка контроллера";
            // 
            // zeroout
            // 
            this.zeroout.Enabled = false;
            this.zeroout.Location = new System.Drawing.Point(20, 43);
            this.zeroout.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.zeroout.Name = "zeroout";
            this.zeroout.Size = new System.Drawing.Size(184, 40);
            this.zeroout.TabIndex = 7;
            this.zeroout.Text = "Проверить Balance Board";
            this.toolTip1.SetToolTip(this.zeroout, "Press this button while no weight is on the balance board, to reset all current r" +
        "aw weight values to zero");
            this.zeroout.UseVisualStyleBackColor = true;
            this.zeroout.Click += new System.EventHandler(this.zeroout_Click);
            // 
            // button_SetCenterOffset
            // 
            this.button_SetCenterOffset.Enabled = false;
            this.button_SetCenterOffset.Location = new System.Drawing.Point(20, 91);
            this.button_SetCenterOffset.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.button_SetCenterOffset.Name = "button_SetCenterOffset";
            this.button_SetCenterOffset.Size = new System.Drawing.Size(184, 52);
            this.button_SetCenterOffset.TabIndex = 2;
            this.button_SetCenterOffset.Text = "Установить центр тяжести";
            this.toolTip1.SetToolTip(this.button_SetCenterOffset, "While standing or sitting on the balance board, click this button to set your cur" +
        "rent balance point as center");
            this.button_SetCenterOffset.UseVisualStyleBackColor = true;
            this.button_SetCenterOffset.Click += new System.EventHandler(this.button_SetCenterOffset_Click);
            // 
            // button_ResetDefaults
            // 
            this.button_ResetDefaults.Location = new System.Drawing.Point(20, 148);
            this.button_ResetDefaults.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.button_ResetDefaults.Name = "button_ResetDefaults";
            this.button_ResetDefaults.Size = new System.Drawing.Size(184, 52);
            this.button_ResetDefaults.TabIndex = 3;
            this.button_ResetDefaults.Text = "Заугрзить настройки поумолчанию";
            this.button_ResetDefaults.UseVisualStyleBackColor = true;
            this.button_ResetDefaults.Click += new System.EventHandler(this.button_ResetDefaults_Click);
            // 
            // button_BluetoothAddDevice
            // 
            this.button_BluetoothAddDevice.Location = new System.Drawing.Point(232, 45);
            this.button_BluetoothAddDevice.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.button_BluetoothAddDevice.Name = "button_BluetoothAddDevice";
            this.button_BluetoothAddDevice.Size = new System.Drawing.Size(244, 71);
            this.button_BluetoothAddDevice.TabIndex = 1;
            this.button_BluetoothAddDevice.Text = "Добавить/Удалить bluetoth подключение";
            this.button_BluetoothAddDevice.UseVisualStyleBackColor = true;
            this.button_BluetoothAddDevice.Click += new System.EventHandler(this.button_BluetoothAddDevice_Click);
            // 
            // checkBox_SendCGtoXY
            // 
            this.checkBox_SendCGtoXY.AutoSize = true;
            this.checkBox_SendCGtoXY.Checked = true;
            this.checkBox_SendCGtoXY.CheckState = System.Windows.Forms.CheckState.Checked;
            this.checkBox_SendCGtoXY.Location = new System.Drawing.Point(8, 29);
            this.checkBox_SendCGtoXY.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.checkBox_SendCGtoXY.Name = "checkBox_SendCGtoXY";
            this.checkBox_SendCGtoXY.Size = new System.Drawing.Size(161, 24);
            this.checkBox_SendCGtoXY.TabIndex = 5;
            this.checkBox_SendCGtoXY.Text = "Send CG to X/Y axes";
            this.toolTip1.SetToolTip(this.checkBox_SendCGtoXY, "Send your center of gravity (balance point) as an X/Y input, to the virtual joyst" +
        "ick device.");
            this.checkBox_SendCGtoXY.UseVisualStyleBackColor = true;
            this.checkBox_SendCGtoXY.CheckedChanged += new System.EventHandler(this.checkBox_SendCGtoXY_CheckedChanged);
            // 
            // groupBox_BalanceRatioTriggers
            // 
            this.groupBox_BalanceRatioTriggers.Controls.Add(this.numericUpDown_TMFB);
            this.groupBox_BalanceRatioTriggers.Controls.Add(this.numericUpDown_TMLR);
            this.groupBox_BalanceRatioTriggers.Controls.Add(this.numericUpDown_TFB);
            this.groupBox_BalanceRatioTriggers.Controls.Add(this.numericUpDown_TLR);
            this.groupBox_BalanceRatioTriggers.Controls.Add(this.label_TMFB);
            this.groupBox_BalanceRatioTriggers.Controls.Add(this.label_TMLR);
            this.groupBox_BalanceRatioTriggers.Controls.Add(this.label_TFB);
            this.groupBox_BalanceRatioTriggers.Controls.Add(this.label_TLR);
            this.groupBox_BalanceRatioTriggers.Location = new System.Drawing.Point(24, 400);
            this.groupBox_BalanceRatioTriggers.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.groupBox_BalanceRatioTriggers.Name = "groupBox_BalanceRatioTriggers";
            this.groupBox_BalanceRatioTriggers.Padding = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.groupBox_BalanceRatioTriggers.Size = new System.Drawing.Size(318, 209);
            this.groupBox_BalanceRatioTriggers.TabIndex = 1;
            this.groupBox_BalanceRatioTriggers.TabStop = false;
            this.groupBox_BalanceRatioTriggers.Text = "Порог реагирования, соотношения ";
            // 
            // numericUpDown_TMFB
            // 
            this.numericUpDown_TMFB.Location = new System.Drawing.Point(237, 160);
            this.numericUpDown_TMFB.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.numericUpDown_TMFB.Maximum = new decimal(new int[] {
            51,
            0,
            0,
            0});
            this.numericUpDown_TMFB.Minimum = new decimal(new int[] {
            1,
            0,
            0,
            0});
            this.numericUpDown_TMFB.Name = "numericUpDown_TMFB";
            this.numericUpDown_TMFB.Size = new System.Drawing.Size(66, 27);
            this.numericUpDown_TMFB.TabIndex = 3;
            this.numericUpDown_TMFB.Value = new decimal(new int[] {
            1,
            0,
            0,
            0});
            this.numericUpDown_TMFB.ValueChanged += new System.EventHandler(this.numericUpDown_TMFB_ValueChanged);
            // 
            // numericUpDown_TMLR
            // 
            this.numericUpDown_TMLR.Location = new System.Drawing.Point(237, 120);
            this.numericUpDown_TMLR.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.numericUpDown_TMLR.Maximum = new decimal(new int[] {
            51,
            0,
            0,
            0});
            this.numericUpDown_TMLR.Minimum = new decimal(new int[] {
            1,
            0,
            0,
            0});
            this.numericUpDown_TMLR.Name = "numericUpDown_TMLR";
            this.numericUpDown_TMLR.Size = new System.Drawing.Size(66, 27);
            this.numericUpDown_TMLR.TabIndex = 2;
            this.numericUpDown_TMLR.Value = new decimal(new int[] {
            1,
            0,
            0,
            0});
            this.numericUpDown_TMLR.ValueChanged += new System.EventHandler(this.numericUpDown_TMLR_ValueChanged);
            // 
            // numericUpDown_TFB
            // 
            this.numericUpDown_TFB.Location = new System.Drawing.Point(237, 80);
            this.numericUpDown_TFB.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.numericUpDown_TFB.Maximum = new decimal(new int[] {
            51,
            0,
            0,
            0});
            this.numericUpDown_TFB.Minimum = new decimal(new int[] {
            1,
            0,
            0,
            0});
            this.numericUpDown_TFB.Name = "numericUpDown_TFB";
            this.numericUpDown_TFB.Size = new System.Drawing.Size(66, 27);
            this.numericUpDown_TFB.TabIndex = 1;
            this.numericUpDown_TFB.Value = new decimal(new int[] {
            1,
            0,
            0,
            0});
            this.numericUpDown_TFB.ValueChanged += new System.EventHandler(this.numericUpDown_TFB_ValueChanged);
            // 
            // numericUpDown_TLR
            // 
            this.numericUpDown_TLR.Location = new System.Drawing.Point(237, 40);
            this.numericUpDown_TLR.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.numericUpDown_TLR.Maximum = new decimal(new int[] {
            51,
            0,
            0,
            0});
            this.numericUpDown_TLR.Minimum = new decimal(new int[] {
            1,
            0,
            0,
            0});
            this.numericUpDown_TLR.Name = "numericUpDown_TLR";
            this.numericUpDown_TLR.Size = new System.Drawing.Size(66, 27);
            this.numericUpDown_TLR.TabIndex = 0;
            this.numericUpDown_TLR.Value = new decimal(new int[] {
            1,
            0,
            0,
            0});
            this.numericUpDown_TLR.ValueChanged += new System.EventHandler(this.numericUpDown_TLR_ValueChanged);
            // 
            // label_TMFB
            // 
            this.label_TMFB.AutoSize = true;
            this.label_TMFB.Location = new System.Drawing.Point(8, 163);
            this.label_TMFB.Margin = new System.Windows.Forms.Padding(4, 0, 4, 0);
            this.label_TMFB.Name = "label_TMFB";
            this.label_TMFB.Size = new System.Drawing.Size(150, 20);
            this.label_TMFB.TabIndex = 0;
            this.label_TMFB.Text = "- М + Вперед / Назад";
            // 
            // label_TMLR
            // 
            this.label_TMLR.AutoSize = true;
            this.label_TMLR.Location = new System.Drawing.Point(8, 123);
            this.label_TMLR.Margin = new System.Windows.Forms.Padding(4, 0, 4, 0);
            this.label_TMLR.Name = "label_TMLR";
            this.label_TMLR.Size = new System.Drawing.Size(129, 20);
            this.label_TMLR.TabIndex = 0;
            this.label_TMLR.Text = "- М + Лево / Право";
            this.label_TMLR.TextAlign = System.Drawing.ContentAlignment.TopCenter;
            // 
            // label_TFB
            // 
            this.label_TFB.AutoSize = true;
            this.label_TFB.Location = new System.Drawing.Point(8, 83);
            this.label_TFB.Margin = new System.Windows.Forms.Padding(4, 0, 4, 0);
            this.label_TFB.Name = "label_TFB";
            this.label_TFB.Size = new System.Drawing.Size(121, 20);
            this.label_TFB.TabIndex = 0;
            this.label_TFB.Text = "- Вперед/ Назад";
            // 
            // label_TLR
            // 
            this.label_TLR.AutoSize = true;
            this.label_TLR.Location = new System.Drawing.Point(8, 43);
            this.label_TLR.Margin = new System.Windows.Forms.Padding(4, 0, 4, 0);
            this.label_TLR.Name = "label_TLR";
            this.label_TLR.Size = new System.Drawing.Size(100, 20);
            this.label_TLR.TabIndex = 0;
            this.label_TLR.Text = "- Лево/ Право";
            this.label_TLR.Click += new System.EventHandler(this.label_TLR_Click);
            // 
            // label_Status
            // 
            this.label_Status.BorderStyle = System.Windows.Forms.BorderStyle.Fixed3D;
            this.label_Status.Location = new System.Drawing.Point(13, 505);
            this.label_Status.Margin = new System.Windows.Forms.Padding(4, 0, 4, 0);
            this.label_Status.Name = "label_Status";
            this.label_Status.Size = new System.Drawing.Size(824, 37);
            this.label_Status.TabIndex = 4;
            this.label_Status.Text = "Статус";
            this.label_Status.TextAlign = System.Drawing.ContentAlignment.MiddleLeft;
            // 
            // groupBox_Actions
            // 
            this.groupBox_Actions.Controls.Add(this.pictureBox2);
            this.groupBox_Actions.Controls.Add(this.groupBox_BalanceRatioTriggers);
            this.groupBox_Actions.Controls.Add(this.checkBox_DisableActions);
            this.groupBox_Actions.Controls.Add(this.numericUpDown_ADR);
            this.groupBox_Actions.Controls.Add(this.numericUpDown_ADL);
            this.groupBox_Actions.Controls.Add(this.numericUpDown_AJ);
            this.groupBox_Actions.Controls.Add(this.numericUpDown_AM);
            this.groupBox_Actions.Controls.Add(this.numericUpDown_AB);
            this.groupBox_Actions.Controls.Add(this.numericUpDown_AF);
            this.groupBox_Actions.Controls.Add(this.comboBox_ADR);
            this.groupBox_Actions.Controls.Add(this.comboBox_AJ);
            this.groupBox_Actions.Controls.Add(this.comboBox_ADL);
            this.groupBox_Actions.Controls.Add(this.label_ActionJump);
            this.groupBox_Actions.Controls.Add(this.label_ActionDiagonalRight);
            this.groupBox_Actions.Controls.Add(this.label_ActionDiagonalLeft);
            this.groupBox_Actions.Controls.Add(this.label_ActionModifier);
            this.groupBox_Actions.Controls.Add(this.label_ActionBackward);
            this.groupBox_Actions.Controls.Add(this.label_ActionForward);
            this.groupBox_Actions.Controls.Add(this.label_ActionRight);
            this.groupBox_Actions.Controls.Add(this.label_ActionLeft);
            this.groupBox_Actions.Controls.Add(this.numericUpDown_AR);
            this.groupBox_Actions.Controls.Add(this.numericUpDown_AL);
            this.groupBox_Actions.Controls.Add(this.comboBox_AM);
            this.groupBox_Actions.Controls.Add(this.comboBox_AF);
            this.groupBox_Actions.Controls.Add(this.comboBox_AB);
            this.groupBox_Actions.Controls.Add(this.comboBox_AR);
            this.groupBox_Actions.Controls.Add(this.comboBox_AL);
            this.groupBox_Actions.Location = new System.Drawing.Point(845, 68);
            this.groupBox_Actions.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.groupBox_Actions.Name = "groupBox_Actions";
            this.groupBox_Actions.Padding = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.groupBox_Actions.Size = new System.Drawing.Size(395, 672);
            this.groupBox_Actions.TabIndex = 2;
            this.groupBox_Actions.TabStop = false;
            this.groupBox_Actions.Text = "Действия";
            this.groupBox_Actions.Enter += new System.EventHandler(this.groupBox_Actions_Enter);
            // 
            // checkBox_DisableActions
            // 
            this.checkBox_DisableActions.AutoSize = true;
            this.checkBox_DisableActions.Location = new System.Drawing.Point(24, 626);
            this.checkBox_DisableActions.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.checkBox_DisableActions.Name = "checkBox_DisableActions";
            this.checkBox_DisableActions.Size = new System.Drawing.Size(198, 24);
            this.checkBox_DisableActions.TabIndex = 0;
            this.checkBox_DisableActions.Text = "Отключить управление";
            this.checkBox_DisableActions.UseVisualStyleBackColor = true;
            this.checkBox_DisableActions.CheckedChanged += new System.EventHandler(this.checkBox_DisableActions_CheckedChanged);
            // 
            // numericUpDown_ADR
            // 
            this.numericUpDown_ADR.Location = new System.Drawing.Point(313, 331);
            this.numericUpDown_ADR.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.numericUpDown_ADR.Maximum = new decimal(new int[] {
            999,
            0,
            0,
            0});
            this.numericUpDown_ADR.Minimum = new decimal(new int[] {
            999,
            0,
            0,
            -2147483648});
            this.numericUpDown_ADR.Name = "numericUpDown_ADR";
            this.numericUpDown_ADR.Size = new System.Drawing.Size(66, 27);
            this.numericUpDown_ADR.TabIndex = 17;
            // 
            // numericUpDown_ADL
            // 
            this.numericUpDown_ADL.Location = new System.Drawing.Point(313, 289);
            this.numericUpDown_ADL.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.numericUpDown_ADL.Maximum = new decimal(new int[] {
            999,
            0,
            0,
            0});
            this.numericUpDown_ADL.Minimum = new decimal(new int[] {
            999,
            0,
            0,
            -2147483648});
            this.numericUpDown_ADL.Name = "numericUpDown_ADL";
            this.numericUpDown_ADL.Size = new System.Drawing.Size(66, 27);
            this.numericUpDown_ADL.TabIndex = 15;
            // 
            // numericUpDown_AJ
            // 
            this.numericUpDown_AJ.Location = new System.Drawing.Point(313, 248);
            this.numericUpDown_AJ.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.numericUpDown_AJ.Maximum = new decimal(new int[] {
            999,
            0,
            0,
            0});
            this.numericUpDown_AJ.Minimum = new decimal(new int[] {
            999,
            0,
            0,
            -2147483648});
            this.numericUpDown_AJ.Name = "numericUpDown_AJ";
            this.numericUpDown_AJ.Size = new System.Drawing.Size(66, 27);
            this.numericUpDown_AJ.TabIndex = 13;
            // 
            // numericUpDown_AM
            // 
            this.numericUpDown_AM.Location = new System.Drawing.Point(313, 206);
            this.numericUpDown_AM.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.numericUpDown_AM.Maximum = new decimal(new int[] {
            999,
            0,
            0,
            0});
            this.numericUpDown_AM.Minimum = new decimal(new int[] {
            999,
            0,
            0,
            -2147483648});
            this.numericUpDown_AM.Name = "numericUpDown_AM";
            this.numericUpDown_AM.Size = new System.Drawing.Size(66, 27);
            this.numericUpDown_AM.TabIndex = 11;
            // 
            // numericUpDown_AB
            // 
            this.numericUpDown_AB.Location = new System.Drawing.Point(313, 165);
            this.numericUpDown_AB.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.numericUpDown_AB.Maximum = new decimal(new int[] {
            999,
            0,
            0,
            0});
            this.numericUpDown_AB.Minimum = new decimal(new int[] {
            999,
            0,
            0,
            -2147483648});
            this.numericUpDown_AB.Name = "numericUpDown_AB";
            this.numericUpDown_AB.Size = new System.Drawing.Size(66, 27);
            this.numericUpDown_AB.TabIndex = 9;
            // 
            // numericUpDown_AF
            // 
            this.numericUpDown_AF.Location = new System.Drawing.Point(313, 123);
            this.numericUpDown_AF.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.numericUpDown_AF.Maximum = new decimal(new int[] {
            999,
            0,
            0,
            0});
            this.numericUpDown_AF.Minimum = new decimal(new int[] {
            999,
            0,
            0,
            -2147483648});
            this.numericUpDown_AF.Name = "numericUpDown_AF";
            this.numericUpDown_AF.Size = new System.Drawing.Size(66, 27);
            this.numericUpDown_AF.TabIndex = 7;
            // 
            // comboBox_ADR
            // 
            this.comboBox_ADR.DropDownStyle = System.Windows.Forms.ComboBoxStyle.DropDownList;
            this.comboBox_ADR.FormattingEnabled = true;
            this.comboBox_ADR.Location = new System.Drawing.Point(139, 331);
            this.comboBox_ADR.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.comboBox_ADR.Name = "comboBox_ADR";
            this.comboBox_ADR.Size = new System.Drawing.Size(166, 28);
            this.comboBox_ADR.TabIndex = 16;
            // 
            // comboBox_AJ
            // 
            this.comboBox_AJ.DropDownStyle = System.Windows.Forms.ComboBoxStyle.DropDownList;
            this.comboBox_AJ.FormattingEnabled = true;
            this.comboBox_AJ.Location = new System.Drawing.Point(139, 248);
            this.comboBox_AJ.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.comboBox_AJ.Name = "comboBox_AJ";
            this.comboBox_AJ.Size = new System.Drawing.Size(166, 28);
            this.comboBox_AJ.TabIndex = 12;
            // 
            // comboBox_ADL
            // 
            this.comboBox_ADL.DropDownStyle = System.Windows.Forms.ComboBoxStyle.DropDownList;
            this.comboBox_ADL.FormattingEnabled = true;
            this.comboBox_ADL.Location = new System.Drawing.Point(139, 289);
            this.comboBox_ADL.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.comboBox_ADL.Name = "comboBox_ADL";
            this.comboBox_ADL.Size = new System.Drawing.Size(166, 28);
            this.comboBox_ADL.TabIndex = 14;
            // 
            // label_ActionJump
            // 
            this.label_ActionJump.AutoSize = true;
            this.label_ActionJump.Location = new System.Drawing.Point(20, 252);
            this.label_ActionJump.Margin = new System.Windows.Forms.Padding(4, 0, 4, 0);
            this.label_ActionJump.Name = "label_ActionJump";
            this.label_ActionJump.Size = new System.Drawing.Size(75, 20);
            this.label_ActionJump.TabIndex = 0;
            this.label_ActionJump.Text = "- Прыжок";
            // 
            // label_ActionDiagonalRight
            // 
            this.label_ActionDiagonalRight.AutoSize = true;
            this.label_ActionDiagonalRight.Location = new System.Drawing.Point(20, 335);
            this.label_ActionDiagonalRight.Margin = new System.Windows.Forms.Padding(4, 0, 4, 0);
            this.label_ActionDiagonalRight.Name = "label_ActionDiagonalRight";
            this.label_ActionDiagonalRight.Size = new System.Drawing.Size(84, 20);
            this.label_ActionDiagonalRight.TabIndex = 0;
            this.label_ActionDiagonalRight.Text = "- Направо /";
            // 
            // label_ActionDiagonalLeft
            // 
            this.label_ActionDiagonalLeft.AutoSize = true;
            this.label_ActionDiagonalLeft.Location = new System.Drawing.Point(20, 294);
            this.label_ActionDiagonalLeft.Margin = new System.Windows.Forms.Padding(4, 0, 4, 0);
            this.label_ActionDiagonalLeft.Name = "label_ActionDiagonalLeft";
            this.label_ActionDiagonalLeft.Size = new System.Drawing.Size(76, 20);
            this.label_ActionDiagonalLeft.TabIndex = 0;
            this.label_ActionDiagonalLeft.Text = "- Налево \\";
            // 
            // label_ActionModifier
            // 
            this.label_ActionModifier.AutoSize = true;
            this.label_ActionModifier.Location = new System.Drawing.Point(20, 214);
            this.label_ActionModifier.Margin = new System.Windows.Forms.Padding(4, 0, 4, 0);
            this.label_ActionModifier.Name = "label_ActionModifier";
            this.label_ActionModifier.Size = new System.Drawing.Size(71, 20);
            this.label_ActionModifier.TabIndex = 0;
            this.label_ActionModifier.Text = "- Modifier";
            // 
            // label_ActionBackward
            // 
            this.label_ActionBackward.AutoSize = true;
            this.label_ActionBackward.Location = new System.Drawing.Point(20, 169);
            this.label_ActionBackward.Margin = new System.Windows.Forms.Padding(4, 0, 4, 0);
            this.label_ActionBackward.Name = "label_ActionBackward";
            this.label_ActionBackward.Size = new System.Drawing.Size(52, 20);
            this.label_ActionBackward.TabIndex = 0;
            this.label_ActionBackward.Text = "- Вниз";
            // 
            // label_ActionForward
            // 
            this.label_ActionForward.AutoSize = true;
            this.label_ActionForward.Location = new System.Drawing.Point(20, 128);
            this.label_ActionForward.Margin = new System.Windows.Forms.Padding(4, 0, 4, 0);
            this.label_ActionForward.Name = "label_ActionForward";
            this.label_ActionForward.Size = new System.Drawing.Size(56, 20);
            this.label_ActionForward.TabIndex = 0;
            this.label_ActionForward.Text = "- Вверх";
            // 
            // label_ActionRight
            // 
            this.label_ActionRight.AutoSize = true;
            this.label_ActionRight.Location = new System.Drawing.Point(20, 86);
            this.label_ActionRight.Margin = new System.Windows.Forms.Padding(4, 0, 4, 0);
            this.label_ActionRight.Name = "label_ActionRight";
            this.label_ActionRight.Size = new System.Drawing.Size(75, 20);
            this.label_ActionRight.TabIndex = 0;
            this.label_ActionRight.Text = "- Нвправо";
            // 
            // label_ActionLeft
            // 
            this.label_ActionLeft.AutoSize = true;
            this.label_ActionLeft.Location = new System.Drawing.Point(20, 45);
            this.label_ActionLeft.Margin = new System.Windows.Forms.Padding(4, 0, 4, 0);
            this.label_ActionLeft.Name = "label_ActionLeft";
            this.label_ActionLeft.Size = new System.Drawing.Size(67, 20);
            this.label_ActionLeft.TabIndex = 0;
            this.label_ActionLeft.Text = "- Налево";
            // 
            // numericUpDown_AR
            // 
            this.numericUpDown_AR.Location = new System.Drawing.Point(313, 82);
            this.numericUpDown_AR.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.numericUpDown_AR.Maximum = new decimal(new int[] {
            999,
            0,
            0,
            0});
            this.numericUpDown_AR.Minimum = new decimal(new int[] {
            999,
            0,
            0,
            -2147483648});
            this.numericUpDown_AR.Name = "numericUpDown_AR";
            this.numericUpDown_AR.Size = new System.Drawing.Size(66, 27);
            this.numericUpDown_AR.TabIndex = 5;
            // 
            // numericUpDown_AL
            // 
            this.numericUpDown_AL.Location = new System.Drawing.Point(313, 40);
            this.numericUpDown_AL.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.numericUpDown_AL.Maximum = new decimal(new int[] {
            999,
            0,
            0,
            0});
            this.numericUpDown_AL.Minimum = new decimal(new int[] {
            999,
            0,
            0,
            -2147483648});
            this.numericUpDown_AL.Name = "numericUpDown_AL";
            this.numericUpDown_AL.Size = new System.Drawing.Size(66, 27);
            this.numericUpDown_AL.TabIndex = 3;
            // 
            // comboBox_AM
            // 
            this.comboBox_AM.DropDownStyle = System.Windows.Forms.ComboBoxStyle.DropDownList;
            this.comboBox_AM.FormattingEnabled = true;
            this.comboBox_AM.Location = new System.Drawing.Point(139, 206);
            this.comboBox_AM.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.comboBox_AM.Name = "comboBox_AM";
            this.comboBox_AM.Size = new System.Drawing.Size(166, 28);
            this.comboBox_AM.TabIndex = 10;
            // 
            // comboBox_AF
            // 
            this.comboBox_AF.DropDownStyle = System.Windows.Forms.ComboBoxStyle.DropDownList;
            this.comboBox_AF.FormattingEnabled = true;
            this.comboBox_AF.Location = new System.Drawing.Point(139, 123);
            this.comboBox_AF.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.comboBox_AF.Name = "comboBox_AF";
            this.comboBox_AF.Size = new System.Drawing.Size(166, 28);
            this.comboBox_AF.TabIndex = 6;
            // 
            // comboBox_AB
            // 
            this.comboBox_AB.DropDownStyle = System.Windows.Forms.ComboBoxStyle.DropDownList;
            this.comboBox_AB.FormattingEnabled = true;
            this.comboBox_AB.Location = new System.Drawing.Point(139, 165);
            this.comboBox_AB.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.comboBox_AB.Name = "comboBox_AB";
            this.comboBox_AB.Size = new System.Drawing.Size(166, 28);
            this.comboBox_AB.TabIndex = 8;
            // 
            // comboBox_AR
            // 
            this.comboBox_AR.DropDownStyle = System.Windows.Forms.ComboBoxStyle.DropDownList;
            this.comboBox_AR.FormattingEnabled = true;
            this.comboBox_AR.Location = new System.Drawing.Point(139, 82);
            this.comboBox_AR.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.comboBox_AR.Name = "comboBox_AR";
            this.comboBox_AR.Size = new System.Drawing.Size(166, 28);
            this.comboBox_AR.TabIndex = 4;
            // 
            // comboBox_AL
            // 
            this.comboBox_AL.DropDownStyle = System.Windows.Forms.ComboBoxStyle.DropDownList;
            this.comboBox_AL.FormattingEnabled = true;
            this.comboBox_AL.Location = new System.Drawing.Point(139, 40);
            this.comboBox_AL.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.comboBox_AL.Name = "comboBox_AL";
            this.comboBox_AL.Size = new System.Drawing.Size(166, 28);
            this.comboBox_AL.TabIndex = 2;
            // 
            // checkBox_EnableJoystick
            // 
            this.checkBox_EnableJoystick.AutoSize = true;
            this.checkBox_EnableJoystick.Location = new System.Drawing.Point(180, 134);
            this.checkBox_EnableJoystick.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.checkBox_EnableJoystick.Name = "checkBox_EnableJoystick";
            this.checkBox_EnableJoystick.Size = new System.Drawing.Size(22, 21);
            this.checkBox_EnableJoystick.TabIndex = 1;
            this.checkBox_EnableJoystick.Tag = "";
            this.toolTip1.SetToolTip(this.checkBox_EnableJoystick, "Sends the data to vJoy driver");
            this.checkBox_EnableJoystick.UseVisualStyleBackColor = true;
            this.checkBox_EnableJoystick.CheckedChanged += new System.EventHandler(this.checkBox_EnableJoystick_CheckedChanged);
            // 
            // consoleBox
            // 
            this.consoleBox.BackColor = System.Drawing.Color.BlueViolet;
            this.consoleBox.Location = new System.Drawing.Point(13, 547);
            this.consoleBox.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.consoleBox.Multiline = true;
            this.consoleBox.Name = "consoleBox";
            this.consoleBox.ReadOnly = true;
            this.consoleBox.ScrollBars = System.Windows.Forms.ScrollBars.Vertical;
            this.consoleBox.Size = new System.Drawing.Size(578, 302);
            this.consoleBox.TabIndex = 7;
            this.consoleBox.Text = "Методики";
            this.consoleBox.TextChanged += new System.EventHandler(this.consoleBox_TextChanged);
            // 
            // checkBox_Send4LoadSensors
            // 
            this.checkBox_Send4LoadSensors.AutoSize = true;
            this.checkBox_Send4LoadSensors.Checked = true;
            this.checkBox_Send4LoadSensors.CheckState = System.Windows.Forms.CheckState.Checked;
            this.checkBox_Send4LoadSensors.Location = new System.Drawing.Point(8, 65);
            this.checkBox_Send4LoadSensors.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.checkBox_Send4LoadSensors.Name = "checkBox_Send4LoadSensors";
            this.checkBox_Send4LoadSensors.Size = new System.Drawing.Size(213, 24);
            this.checkBox_Send4LoadSensors.TabIndex = 9;
            this.checkBox_Send4LoadSensors.Text = "Send 4 load sensors values";
            this.toolTip1.SetToolTip(this.checkBox_Send4LoadSensors, resources.GetString("checkBox_Send4LoadSensors.ToolTip"));
            this.checkBox_Send4LoadSensors.UseVisualStyleBackColor = true;
            this.checkBox_Send4LoadSensors.CheckedChanged += new System.EventHandler(this.checkBox_Send4LoadSensors_CheckedChanged);
            // 
            // groupBox_vJoy_output
            // 
            this.groupBox_vJoy_output.Controls.Add(this.checkBox_ShowValuesInConsole);
            this.groupBox_vJoy_output.Controls.Add(this.label1);
            this.groupBox_vJoy_output.Controls.Add(this.VJoyIDUpDown);
            this.groupBox_vJoy_output.Controls.Add(this.checkBox_Send4LoadSensors);
            this.groupBox_vJoy_output.Controls.Add(this.checkBox_EnableJoystick);
            this.groupBox_vJoy_output.Controls.Add(this.checkBox_SendCGtoXY);
            this.groupBox_vJoy_output.Location = new System.Drawing.Point(601, 552);
            this.groupBox_vJoy_output.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.groupBox_vJoy_output.Name = "groupBox_vJoy_output";
            this.groupBox_vJoy_output.Padding = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.groupBox_vJoy_output.Size = new System.Drawing.Size(236, 189);
            this.groupBox_vJoy_output.TabIndex = 10;
            this.groupBox_vJoy_output.TabStop = false;
            this.groupBox_vJoy_output.Text = "vJoy output";
            this.groupBox_vJoy_output.Visible = false;
            // 
            // checkBox_ShowValuesInConsole
            // 
            this.checkBox_ShowValuesInConsole.AutoSize = true;
            this.checkBox_ShowValuesInConsole.Location = new System.Drawing.Point(8, 100);
            this.checkBox_ShowValuesInConsole.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.checkBox_ShowValuesInConsole.Name = "checkBox_ShowValuesInConsole";
            this.checkBox_ShowValuesInConsole.Size = new System.Drawing.Size(186, 24);
            this.checkBox_ShowValuesInConsole.TabIndex = 13;
            this.checkBox_ShowValuesInConsole.Text = "Show values in console";
            this.toolTip1.SetToolTip(this.checkBox_ShowValuesInConsole, "print the measured values to the vJoy Console");
            this.checkBox_ShowValuesInConsole.UseVisualStyleBackColor = true;
            this.checkBox_ShowValuesInConsole.CheckedChanged += new System.EventHandler(this.ShowValues_CheckedChanged);
            // 
            // label1
            // 
            this.label1.AutoSize = true;
            this.label1.Location = new System.Drawing.Point(4, 149);
            this.label1.Margin = new System.Windows.Forms.Padding(4, 0, 4, 0);
            this.label1.Name = "label1";
            this.label1.Size = new System.Drawing.Size(104, 20);
            this.label1.TabIndex = 12;
            this.label1.Text = "VJoy Device ID:";
            this.toolTip1.SetToolTip(this.label1, "Leave this on 1, unless you\'re using multiple virtual joysticks, and would like t" +
        "o change the enumeration for the wii balance board device.");
            // 
            // VJoyIDUpDown
            // 
            this.VJoyIDUpDown.Location = new System.Drawing.Point(117, 145);
            this.VJoyIDUpDown.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.VJoyIDUpDown.Maximum = new decimal(new int[] {
            16,
            0,
            0,
            0});
            this.VJoyIDUpDown.Minimum = new decimal(new int[] {
            1,
            0,
            0,
            0});
            this.VJoyIDUpDown.Name = "VJoyIDUpDown";
            this.VJoyIDUpDown.Size = new System.Drawing.Size(46, 27);
            this.VJoyIDUpDown.TabIndex = 11;
            this.toolTip1.SetToolTip(this.VJoyIDUpDown, "Noramlly leave this on 1. Unless you have several virtual joystick devices config" +
        "ured.");
            this.VJoyIDUpDown.Value = new decimal(new int[] {
            1,
            0,
            0,
            0});
            // 
            // checkBox_StartupAutoConnect
            // 
            this.checkBox_StartupAutoConnect.AutoSize = true;
            this.checkBox_StartupAutoConnect.Location = new System.Drawing.Point(8, 29);
            this.checkBox_StartupAutoConnect.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.checkBox_StartupAutoConnect.Name = "checkBox_StartupAutoConnect";
            this.checkBox_StartupAutoConnect.Size = new System.Drawing.Size(250, 24);
            this.checkBox_StartupAutoConnect.TabIndex = 0;
            this.checkBox_StartupAutoConnect.Text = "Подключаться при включении";
            this.toolTip1.SetToolTip(this.checkBox_StartupAutoConnect, "To save you from clicking \'Connect to Wii Balance Board\' each time you launch Wii" +
        " Balance Walker");
            this.checkBox_StartupAutoConnect.UseVisualStyleBackColor = true;
            this.checkBox_StartupAutoConnect.Visible = false;
            this.checkBox_StartupAutoConnect.CheckedChanged += new System.EventHandler(this.checkBox_StartupAutoConnect_CheckedChanged);
            // 
            // startupOptions
            // 
            this.startupOptions.Controls.Add(this.checkBox_StartMinimized);
            this.startupOptions.Controls.Add(this.checkBox_AutoTare);
            this.startupOptions.Controls.Add(this.checkBox_StartupAutoConnect);
            this.startupOptions.Location = new System.Drawing.Point(520, 292);
            this.startupOptions.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.startupOptions.Name = "startupOptions";
            this.startupOptions.Padding = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.startupOptions.Size = new System.Drawing.Size(317, 209);
            this.startupOptions.TabIndex = 12;
            this.startupOptions.TabStop = false;
            this.startupOptions.Text = "Стартовые настройки";
            this.startupOptions.Visible = false;
            this.startupOptions.Enter += new System.EventHandler(this.startupOptions_Enter);
            // 
            // checkBox_StartMinimized
            // 
            this.checkBox_StartMinimized.AutoSize = true;
            this.checkBox_StartMinimized.Location = new System.Drawing.Point(17, 99);
            this.checkBox_StartMinimized.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.checkBox_StartMinimized.Name = "checkBox_StartMinimized";
            this.checkBox_StartMinimized.Size = new System.Drawing.Size(251, 24);
            this.checkBox_StartMinimized.TabIndex = 2;
            this.checkBox_StartMinimized.Text = "подключть функцию Minimized";
            this.checkBox_StartMinimized.UseVisualStyleBackColor = true;
            this.checkBox_StartMinimized.Visible = false;
            this.checkBox_StartMinimized.CheckedChanged += new System.EventHandler(this.checkBox_StartMinimized_CheckedChanged);
            // 
            // checkBox_AutoTare
            // 
            this.checkBox_AutoTare.AutoSize = true;
            this.checkBox_AutoTare.Location = new System.Drawing.Point(8, 65);
            this.checkBox_AutoTare.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.checkBox_AutoTare.Name = "checkBox_AutoTare";
            this.checkBox_AutoTare.Size = new System.Drawing.Size(329, 24);
            this.checkBox_AutoTare.TabIndex = 1;
            this.checkBox_AutoTare.Text = "Проверять подкючение после включения ";
            this.checkBox_AutoTare.UseVisualStyleBackColor = true;
            this.checkBox_AutoTare.Visible = false;
            this.checkBox_AutoTare.CheckedChanged += new System.EventHandler(this.checkBox_AutoTare_CheckedChanged);
            // 
            // button6
            // 
            this.button6.Location = new System.Drawing.Point(313, 689);
            this.button6.Name = "button6";
            this.button6.Size = new System.Drawing.Size(242, 52);
            this.button6.TabIndex = 3;
            this.button6.Text = "База данных";
            this.button6.UseVisualStyleBackColor = true;
            this.button6.Click += new System.EventHandler(this.button6_Click);
            // 
            // button2
            // 
            this.button2.Location = new System.Drawing.Point(313, 631);
            this.button2.Name = "button2";
            this.button2.Size = new System.Drawing.Size(242, 52);
            this.button2.TabIndex = 4;
            this.button2.Text = "Змейка";
            this.button2.UseVisualStyleBackColor = true;
            this.button2.Click += new System.EventHandler(this.button2_Click);
            // 
            // button1
            // 
            this.button1.Location = new System.Drawing.Point(51, 584);
            this.button1.Name = "button1";
            this.button1.Size = new System.Drawing.Size(254, 35);
            this.button1.TabIndex = 3;
            this.button1.Text = "Тест Ромбрга";
            this.button1.UseVisualStyleBackColor = true;
            this.button1.Click += new System.EventHandler(this.button1_Click);
            // 
            // timer1
            // 
            this.timer1.Interval = 1;
            this.timer1.Tick += new System.EventHandler(this.timer1_Tick);
            // 
            // timer2
            // 
            this.timer2.Tick += new System.EventHandler(this.timer2_Tick);
            // 
            // timer3
            // 
            this.timer3.Enabled = true;
            this.timer3.Tick += new System.EventHandler(this.timer3_Tick);
            // 
            // button4
            // 
            this.button4.Location = new System.Drawing.Point(311, 581);
            this.button4.Name = "button4";
            this.button4.Size = new System.Drawing.Size(244, 46);
            this.button4.TabIndex = 17;
            this.button4.Text = "Тренировка";
            this.button4.UseVisualStyleBackColor = true;
            this.button4.Click += new System.EventHandler(this.button4_Click);
            // 
            // button3
            // 
            this.button3.Location = new System.Drawing.Point(51, 667);
            this.button3.Name = "button3";
            this.button3.Size = new System.Drawing.Size(252, 32);
            this.button3.TabIndex = 18;
            this.button3.Text = "Тест Фукуды";
            this.button3.UseVisualStyleBackColor = true;
            this.button3.Click += new System.EventHandler(this.button3_Click_1);
            // 
            // button5
            // 
            this.button5.Location = new System.Drawing.Point(51, 705);
            this.button5.Name = "button5";
            this.button5.Size = new System.Drawing.Size(252, 36);
            this.button5.TabIndex = 19;
            this.button5.Text = "Тест на пределы устойчивости";
            this.button5.UseVisualStyleBackColor = true;
            this.button5.Click += new System.EventHandler(this.button5_Click);
            // 
            // panel1
            // 
            this.panel1.BackColor = System.Drawing.Color.Indigo;
            this.panel1.Controls.Add(this.button7);
            this.panel1.ForeColor = System.Drawing.Color.DarkSlateBlue;
            this.panel1.Location = new System.Drawing.Point(-4, -5);
            this.panel1.Name = "panel1";
            this.panel1.Size = new System.Drawing.Size(1267, 65);
            this.panel1.TabIndex = 20;
            // 
            // button7
            // 
            this.button7.Location = new System.Drawing.Point(1207, 17);
            this.button7.Name = "button7";
            this.button7.Size = new System.Drawing.Size(37, 30);
            this.button7.TabIndex = 0;
            this.button7.Text = "X";
            this.button7.UseVisualStyleBackColor = true;
            this.button7.Click += new System.EventHandler(this.button7_Click);
            // 
            // button8
            // 
            this.button8.Location = new System.Drawing.Point(51, 630);
            this.button8.Name = "button8";
            this.button8.Size = new System.Drawing.Size(254, 31);
            this.button8.TabIndex = 21;
            this.button8.Text = "Тест на равновесие ";
            this.button8.UseVisualStyleBackColor = true;
            this.button8.Click += new System.EventHandler(this.button8_Click);
            // 
            // pictureBox1
            // 
            this.pictureBox1.Location = new System.Drawing.Point(-22, -22);
            this.pictureBox1.Name = "pictureBox1";
            this.pictureBox1.Size = new System.Drawing.Size(100, 50);
            this.pictureBox1.TabIndex = 22;
            this.pictureBox1.TabStop = false;
            // 
            // timer4
            // 
            this.timer4.Enabled = true;
            this.timer4.Tick += new System.EventHandler(this.timer4_Tick);
            // 
            // pictureBox2
            // 
            this.pictureBox2.BackColor = System.Drawing.Color.RoyalBlue;
            this.pictureBox2.Location = new System.Drawing.Point(-1, -10);
            this.pictureBox2.Name = "pictureBox2";
            this.pictureBox2.Size = new System.Drawing.Size(389, 377);
            this.pictureBox2.TabIndex = 24;
            this.pictureBox2.TabStop = false;
            // 
            // label_brY
            // 
            this.label_brY.AutoSize = true;
            this.label_brY.Location = new System.Drawing.Point(135, 49);
            this.label_brY.Margin = new System.Windows.Forms.Padding(4, 0, 4, 0);
            this.label_brY.Name = "label_brY";
            this.label_brY.Size = new System.Drawing.Size(18, 20);
            this.label_brY.TabIndex = 0;
            this.label_brY.Text = "0";
            this.label_brY.Click += new System.EventHandler(this.label_brY_Click);
            // 
            // label_brDL
            // 
            this.label_brDL.AutoSize = true;
            this.label_brDL.Location = new System.Drawing.Point(34, 117);
            this.label_brDL.Margin = new System.Windows.Forms.Padding(4, 0, 4, 0);
            this.label_brDL.Name = "label_brDL";
            this.label_brDL.Size = new System.Drawing.Size(24, 20);
            this.label_brDL.TabIndex = 0;
            this.label_brDL.Text = "DL";
            // 
            // label_brDR
            // 
            this.label_brDR.AutoSize = true;
            this.label_brDR.Location = new System.Drawing.Point(135, 117);
            this.label_brDR.Margin = new System.Windows.Forms.Padding(4, 0, 4, 0);
            this.label_brDR.Name = "label_brDR";
            this.label_brDR.Size = new System.Drawing.Size(27, 20);
            this.label_brDR.TabIndex = 0;
            this.label_brDR.Text = "DR";
            // 
            // label_brX
            // 
            this.label_brX.AutoSize = true;
            this.label_brX.Location = new System.Drawing.Point(34, 49);
            this.label_brX.Margin = new System.Windows.Forms.Padding(4, 0, 4, 0);
            this.label_brX.Name = "label_brX";
            this.label_brX.Size = new System.Drawing.Size(18, 20);
            this.label_brX.TabIndex = 0;
            this.label_brX.Text = "0";
            // 
            // label_brDF
            // 
            this.label_brDF.AutoSize = true;
            this.label_brDF.Location = new System.Drawing.Point(87, 174);
            this.label_brDF.Margin = new System.Windows.Forms.Padding(4, 0, 4, 0);
            this.label_brDF.Name = "label_brDF";
            this.label_brDF.Size = new System.Drawing.Size(24, 20);
            this.label_brDF.TabIndex = 0;
            this.label_brDF.Text = "DF";
            // 
            // textBox1
            // 
            this.textBox1.Location = new System.Drawing.Point(13, 163);
            this.textBox1.Name = "textBox1";
            this.textBox1.Size = new System.Drawing.Size(48, 27);
            this.textBox1.TabIndex = 18;
            this.textBox1.Text = "50";
            this.textBox1.TextChanged += new System.EventHandler(this.textBox1_TextChanged);
            // 
            // textBox2
            // 
            this.textBox2.Location = new System.Drawing.Point(139, 164);
            this.textBox2.Name = "textBox2";
            this.textBox2.Size = new System.Drawing.Size(56, 27);
            this.textBox2.TabIndex = 19;
            this.textBox2.Text = "50";
            this.textBox2.TextChanged += new System.EventHandler(this.textBox2_TextChanged);
            // 
            // groupBox_BalanceRatio
            // 
            this.groupBox_BalanceRatio.Controls.Add(this.textBox2);
            this.groupBox_BalanceRatio.Controls.Add(this.textBox1);
            this.groupBox_BalanceRatio.Controls.Add(this.label_brDF);
            this.groupBox_BalanceRatio.Controls.Add(this.label_brX);
            this.groupBox_BalanceRatio.Controls.Add(this.label_brDR);
            this.groupBox_BalanceRatio.Controls.Add(this.label_brDL);
            this.groupBox_BalanceRatio.Controls.Add(this.label_brY);
            this.groupBox_BalanceRatio.Location = new System.Drawing.Point(637, 68);
            this.groupBox_BalanceRatio.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.groupBox_BalanceRatio.Name = "groupBox_BalanceRatio";
            this.groupBox_BalanceRatio.Padding = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.groupBox_BalanceRatio.Size = new System.Drawing.Size(200, 214);
            this.groupBox_BalanceRatio.TabIndex = 5;
            this.groupBox_BalanceRatio.TabStop = false;
            this.groupBox_BalanceRatio.Text = "Соотношение баланса";
            // 
            // label_owrBR
            // 
            this.label_owrBR.AutoSize = true;
            this.label_owrBR.Location = new System.Drawing.Point(135, 117);
            this.label_owrBR.Margin = new System.Windows.Forms.Padding(4, 0, 4, 0);
            this.label_owrBR.Name = "label_owrBR";
            this.label_owrBR.Size = new System.Drawing.Size(27, 20);
            this.label_owrBR.TabIndex = 0;
            this.label_owrBR.Text = "BR";
            // 
            // label_owrBL
            // 
            this.label_owrBL.AutoSize = true;
            this.label_owrBL.Location = new System.Drawing.Point(34, 117);
            this.label_owrBL.Margin = new System.Windows.Forms.Padding(4, 0, 4, 0);
            this.label_owrBL.Name = "label_owrBL";
            this.label_owrBL.Size = new System.Drawing.Size(24, 20);
            this.label_owrBL.TabIndex = 0;
            this.label_owrBL.Text = "BL";
            // 
            // label_owrTR
            // 
            this.label_owrTR.AutoSize = true;
            this.label_owrTR.Location = new System.Drawing.Point(135, 49);
            this.label_owrTR.Margin = new System.Windows.Forms.Padding(4, 0, 4, 0);
            this.label_owrTR.Name = "label_owrTR";
            this.label_owrTR.Size = new System.Drawing.Size(25, 20);
            this.label_owrTR.TabIndex = 0;
            this.label_owrTR.Text = "TR";
            // 
            // label_owrTL
            // 
            this.label_owrTL.AutoSize = true;
            this.label_owrTL.Location = new System.Drawing.Point(34, 47);
            this.label_owrTL.Margin = new System.Windows.Forms.Padding(4, 0, 4, 0);
            this.label_owrTL.Name = "label_owrTL";
            this.label_owrTL.Size = new System.Drawing.Size(22, 20);
            this.label_owrTL.TabIndex = 0;
            this.label_owrTL.Text = "TL";
            // 
            // groupBox_OffsetWeightRatio
            // 
            this.groupBox_OffsetWeightRatio.Controls.Add(this.label_owrTL);
            this.groupBox_OffsetWeightRatio.Controls.Add(this.label_owrTR);
            this.groupBox_OffsetWeightRatio.Controls.Add(this.label_owrBL);
            this.groupBox_OffsetWeightRatio.Controls.Add(this.label_owrBR);
            this.groupBox_OffsetWeightRatio.Location = new System.Drawing.Point(429, 68);
            this.groupBox_OffsetWeightRatio.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.groupBox_OffsetWeightRatio.Name = "groupBox_OffsetWeightRatio";
            this.groupBox_OffsetWeightRatio.Padding = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.groupBox_OffsetWeightRatio.Size = new System.Drawing.Size(200, 214);
            this.groupBox_OffsetWeightRatio.TabIndex = 4;
            this.groupBox_OffsetWeightRatio.TabStop = false;
            this.groupBox_OffsetWeightRatio.Text = "Соотношение  данных";
            // 
            // FormMain
            // 
            this.AutoScaleDimensions = new System.Drawing.SizeF(8F, 20F);
            this.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
            this.BackColor = System.Drawing.Color.BlueViolet;
            this.ClientSize = new System.Drawing.Size(1259, 887);
            this.Controls.Add(this.pictureBox1);
            this.Controls.Add(this.button8);
            this.Controls.Add(this.panel1);
            this.Controls.Add(this.button6);
            this.Controls.Add(this.button5);
            this.Controls.Add(this.button3);
            this.Controls.Add(this.button4);
            this.Controls.Add(this.button2);
            this.Controls.Add(this.startupOptions);
            this.Controls.Add(this.button1);
            this.Controls.Add(this.groupBox_vJoy_output);
            this.Controls.Add(this.consoleBox);
            this.Controls.Add(this.label_Status);
            this.Controls.Add(this.groupBox_General);
            this.Controls.Add(this.groupBox_OffsetWeightRatio);
            this.Controls.Add(this.groupBox_OffsetWeight);
            this.Controls.Add(this.groupBox_RawWeight);
            this.Controls.Add(this.groupBox_Actions);
            this.Controls.Add(this.groupBox_BalanceRatio);
            this.Font = new System.Drawing.Font("Impact", 8F, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, ((byte)(204)));
            this.FormBorderStyle = System.Windows.Forms.FormBorderStyle.None;
            this.Margin = new System.Windows.Forms.Padding(4, 5, 4, 5);
            this.MaximizeBox = false;
            this.Name = "FormMain";
            this.StartPosition = System.Windows.Forms.FormStartPosition.CenterScreen;
            this.Text = "Стабилоплатформа стартовое окно";
            this.FormClosing += new System.Windows.Forms.FormClosingEventHandler(this.FormMain_FormClosing);
            this.Load += new System.EventHandler(this.FormMain_Load);
            this.groupBox_RawWeight.ResumeLayout(false);
            this.groupBox_RawWeight.PerformLayout();
            this.groupBox_OffsetWeight.ResumeLayout(false);
            this.groupBox_OffsetWeight.PerformLayout();
            this.groupBox_General.ResumeLayout(false);
            this.groupBox_BalanceRatioTriggers.ResumeLayout(false);
            this.groupBox_BalanceRatioTriggers.PerformLayout();
            ((System.ComponentModel.ISupportInitialize)(this.numericUpDown_TMFB)).EndInit();
            ((System.ComponentModel.ISupportInitialize)(this.numericUpDown_TMLR)).EndInit();
            ((System.ComponentModel.ISupportInitialize)(this.numericUpDown_TFB)).EndInit();
            ((System.ComponentModel.ISupportInitialize)(this.numericUpDown_TLR)).EndInit();
            this.groupBox_Actions.ResumeLayout(false);
            this.groupBox_Actions.PerformLayout();
            ((System.ComponentModel.ISupportInitialize)(this.numericUpDown_ADR)).EndInit();
            ((System.ComponentModel.ISupportInitialize)(this.numericUpDown_ADL)).EndInit();
            ((System.ComponentModel.ISupportInitialize)(this.numericUpDown_AJ)).EndInit();
            ((System.ComponentModel.ISupportInitialize)(this.numericUpDown_AM)).EndInit();
            ((System.ComponentModel.ISupportInitialize)(this.numericUpDown_AB)).EndInit();
            ((System.ComponentModel.ISupportInitialize)(this.numericUpDown_AF)).EndInit();
            ((System.ComponentModel.ISupportInitialize)(this.numericUpDown_AR)).EndInit();
            ((System.ComponentModel.ISupportInitialize)(this.numericUpDown_AL)).EndInit();
            this.groupBox_vJoy_output.ResumeLayout(false);
            this.groupBox_vJoy_output.PerformLayout();
            ((System.ComponentModel.ISupportInitialize)(this.VJoyIDUpDown)).EndInit();
            this.startupOptions.ResumeLayout(false);
            this.startupOptions.PerformLayout();
            this.panel1.ResumeLayout(false);
            ((System.ComponentModel.ISupportInitialize)(this.pictureBox1)).EndInit();
            ((System.ComponentModel.ISupportInitialize)(this.pictureBox2)).EndInit();
            this.groupBox_BalanceRatio.ResumeLayout(false);
            this.groupBox_BalanceRatio.PerformLayout();
            this.groupBox_OffsetWeightRatio.ResumeLayout(false);
            this.groupBox_OffsetWeightRatio.PerformLayout();
            this.ResumeLayout(false);
            this.PerformLayout();

        }

        #endregion

        public System.Windows.Forms.Label label_rwWT;
        public System.Windows.Forms.Button button_Connect;
        public System.Windows.Forms.GroupBox groupBox_RawWeight;
        public System.Windows.Forms.Label label_rwBR;
        public System.Windows.Forms.Label label_rwBL;
        public System.Windows.Forms.Label label_rwTR;
        public System.Windows.Forms.Label label_rwTL;
        public System.Windows.Forms.GroupBox groupBox_OffsetWeight;
        public System.Windows.Forms.Label label_owTL;
        public System.Windows.Forms.Label label_owTR;
        public System.Windows.Forms.Label label_owBL;
        public System.Windows.Forms.Label label_owBR;
        public System.Windows.Forms.GroupBox groupBox_General;
        public System.Windows.Forms.GroupBox groupBox_BalanceRatioTriggers;
        public System.Windows.Forms.NumericUpDown numericUpDown_TMFB;
        public System.Windows.Forms.NumericUpDown numericUpDown_TMLR;
        public System.Windows.Forms.NumericUpDown numericUpDown_TFB;
        public System.Windows.Forms.NumericUpDown numericUpDown_TLR;
        public System.Windows.Forms.Label label_TMFB;
        public System.Windows.Forms.Label label_TMLR;
        public System.Windows.Forms.Label label_TFB;
        public System.Windows.Forms.Label label_TLR;
        public System.Windows.Forms.Label label_Status;
        public System.Windows.Forms.Button button_BluetoothAddDevice;
        public System.Windows.Forms.GroupBox groupBox_Actions;
        public System.Windows.Forms.ComboBox comboBox_AM;
        public System.Windows.Forms.ComboBox comboBox_AF;
        public System.Windows.Forms.ComboBox comboBox_AB;
        public System.Windows.Forms.ComboBox comboBox_AR;
        public System.Windows.Forms.ComboBox comboBox_AL;
        public System.Windows.Forms.Label label_ActionJump;
        public System.Windows.Forms.Label label_ActionDiagonalRight;
        public System.Windows.Forms.Label label_ActionDiagonalLeft;
        public System.Windows.Forms.Label label_ActionModifier;
        public System.Windows.Forms.Label label_ActionBackward;
        public System.Windows.Forms.Label label_ActionForward;
        public System.Windows.Forms.Label label_ActionRight;
        public System.Windows.Forms.Label label_ActionLeft;
        public System.Windows.Forms.NumericUpDown numericUpDown_AR;
        public System.Windows.Forms.NumericUpDown numericUpDown_AL;
        public System.Windows.Forms.NumericUpDown numericUpDown_ADR;
        public System.Windows.Forms.NumericUpDown numericUpDown_ADL;
        public System.Windows.Forms.NumericUpDown numericUpDown_AJ;
        public System.Windows.Forms.NumericUpDown numericUpDown_AM;
        public System.Windows.Forms.NumericUpDown numericUpDown_AB;
        public System.Windows.Forms.NumericUpDown numericUpDown_AF;
        public System.Windows.Forms.ComboBox comboBox_ADR;
        public System.Windows.Forms.ComboBox comboBox_AJ;
        public System.Windows.Forms.ComboBox comboBox_ADL;
        public System.Windows.Forms.Button button_SetCenterOffset;
        public System.Windows.Forms.Button button_ResetDefaults;
        public System.Windows.Forms.CheckBox checkBox_DisableActions;
        public System.Windows.Forms.Label label_owWT;
        public System.Windows.Forms.CheckBox checkBox_EnableJoystick;
        public System.Windows.Forms.CheckBox checkBox_SendCGtoXY;
        public System.Windows.Forms.Button zeroout;
        public System.Windows.Forms.TextBox consoleBox;
        public System.Windows.Forms.CheckBox checkBox_Send4LoadSensors;
        public System.Windows.Forms.GroupBox groupBox_vJoy_output;
        public System.Windows.Forms.ToolTip toolTip1;
        public System.Windows.Forms.NumericUpDown VJoyIDUpDown;
        public System.ComponentModel.BackgroundWorker backgroundWorker1;
        public System.Windows.Forms.Label label1;
        public System.Windows.Forms.CheckBox checkBox_ShowValuesInConsole;
        public System.Windows.Forms.GroupBox startupOptions;
        public System.Windows.Forms.CheckBox checkBox_StartupAutoConnect;
        public System.Windows.Forms.CheckBox checkBox_AutoTare;
        public System.Windows.Forms.CheckBox checkBox_StartMinimized;
        public System.Windows.Forms.Button button1;
        public System.Windows.Forms.Button button2;
        public System.Windows.Forms.Timer timer1;
        public System.Windows.Forms.Timer timer2;
        public System.IO.Ports.SerialPort serialPort1;
        public System.Windows.Forms.Timer timer3;
        public string changes ="a";
        public System.Windows.Forms.Button button4;
        private System.Windows.Forms.Button button3;
        private System.Windows.Forms.Button button5;
        private System.Windows.Forms.Button button6;
        private System.Windows.Forms.Panel panel1;
        private System.Windows.Forms.Button button7;
        private System.Windows.Forms.Button button8;
        private System.Windows.Forms.PictureBox pictureBox1;
        private System.Windows.Forms.Timer timer4;
        private System.Windows.Forms.PictureBox pictureBox2;
        public System.Windows.Forms.Label label_brY;
        public System.Windows.Forms.Label label_brDL;
        public System.Windows.Forms.Label label_brDR;
        public System.Windows.Forms.Label label_brX;
        public System.Windows.Forms.Label label_brDF;
        private System.Windows.Forms.TextBox textBox1;
        private System.Windows.Forms.TextBox textBox2;
        public System.Windows.Forms.GroupBox groupBox_BalanceRatio;
        public System.Windows.Forms.Label label_owrBR;
        public System.Windows.Forms.Label label_owrBL;
        public System.Windows.Forms.Label label_owrTR;
        public System.Windows.Forms.Label label_owrTL;
        public System.Windows.Forms.GroupBox groupBox_OffsetWeightRatio;
    }
}


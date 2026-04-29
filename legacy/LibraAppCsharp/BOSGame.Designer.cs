namespace WiiBalanceWalker
{
    partial class BOSGame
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
            this.timer1 = new System.Windows.Forms.Timer(this.components);
            this.folderBrowserDialog1 = new System.Windows.Forms.FolderBrowserDialog();
            this.offButton = new System.Windows.Forms.Button();
            this.onButton = new System.Windows.Forms.Button();
            this.serialPort1 = new System.IO.Ports.SerialPort(this.components);
            this.pictureBoxVertical = new System.Windows.Forms.PictureBox();
            this.pictureBoxHorisontal = new System.Windows.Forms.PictureBox();
            this.pictureBoxCircul = new System.Windows.Forms.PictureBox();
            this.pictureBox1 = new System.Windows.Forms.PictureBox();
            this.comboBox1 = new System.Windows.Forms.ComboBox();
            this.label1 = new System.Windows.Forms.Label();
            this.label2 = new System.Windows.Forms.Label();
            this.panel1 = new System.Windows.Forms.Panel();
            this.button1 = new System.Windows.Forms.Button();
            this.button2 = new System.Windows.Forms.Button();
            ((System.ComponentModel.ISupportInitialize)(this.pictureBoxVertical)).BeginInit();
            ((System.ComponentModel.ISupportInitialize)(this.pictureBoxHorisontal)).BeginInit();
            ((System.ComponentModel.ISupportInitialize)(this.pictureBoxCircul)).BeginInit();
            ((System.ComponentModel.ISupportInitialize)(this.pictureBox1)).BeginInit();
            this.panel1.SuspendLayout();
            this.SuspendLayout();
            // 
            // timer1
            // 
            this.timer1.Enabled = true;
            this.timer1.Interval = 10;
            this.timer1.Tick += new System.EventHandler(this.timer1_Tick);
            // 
            // offButton
            // 
            this.offButton.Location = new System.Drawing.Point(11, 358);
            this.offButton.Name = "offButton";
            this.offButton.Size = new System.Drawing.Size(105, 41);
            this.offButton.TabIndex = 12;
            this.offButton.Text = "Остановить ";
            this.offButton.UseVisualStyleBackColor = true;
            this.offButton.Click += new System.EventHandler(this.offButton_Click);
            // 
            // onButton
            // 
            this.onButton.Location = new System.Drawing.Point(11, 419);
            this.onButton.Name = "onButton";
            this.onButton.Size = new System.Drawing.Size(105, 43);
            this.onButton.TabIndex = 11;
            this.onButton.Text = "Запустить ";
            this.onButton.UseVisualStyleBackColor = true;
            this.onButton.Click += new System.EventHandler(this.onButton_Click);
            // 
            // serialPort1
            // 
            this.serialPort1.PortName = "COM3";
            // 
            // pictureBoxVertical
            // 
            this.pictureBoxVertical.BorderStyle = System.Windows.Forms.BorderStyle.Fixed3D;
            this.pictureBoxVertical.Image = global::WiiBalanceWalker.Properties.Resources.i__2_;
            this.pictureBoxVertical.Location = new System.Drawing.Point(316, 358);
            this.pictureBoxVertical.Name = "pictureBoxVertical";
            this.pictureBoxVertical.Size = new System.Drawing.Size(102, 104);
            this.pictureBoxVertical.SizeMode = System.Windows.Forms.PictureBoxSizeMode.StretchImage;
            this.pictureBoxVertical.TabIndex = 15;
            this.pictureBoxVertical.TabStop = false;
            this.pictureBoxVertical.Click += new System.EventHandler(this.pictureBoxVertical_Click);
            // 
            // pictureBoxHorisontal
            // 
            this.pictureBoxHorisontal.BorderStyle = System.Windows.Forms.BorderStyle.Fixed3D;
            this.pictureBoxHorisontal.Image = global::WiiBalanceWalker.Properties.Resources.maxresdefault;
            this.pictureBoxHorisontal.Location = new System.Drawing.Point(451, 358);
            this.pictureBoxHorisontal.Name = "pictureBoxHorisontal";
            this.pictureBoxHorisontal.Size = new System.Drawing.Size(102, 104);
            this.pictureBoxHorisontal.SizeMode = System.Windows.Forms.PictureBoxSizeMode.StretchImage;
            this.pictureBoxHorisontal.TabIndex = 14;
            this.pictureBoxHorisontal.TabStop = false;
            this.pictureBoxHorisontal.Click += new System.EventHandler(this.pictureBoxHorisontal_Click);
            // 
            // pictureBoxCircul
            // 
            this.pictureBoxCircul.Image = global::WiiBalanceWalker.Properties.Resources.i;
            this.pictureBoxCircul.Location = new System.Drawing.Point(170, 358);
            this.pictureBoxCircul.Name = "pictureBoxCircul";
            this.pictureBoxCircul.Size = new System.Drawing.Size(102, 104);
            this.pictureBoxCircul.SizeMode = System.Windows.Forms.PictureBoxSizeMode.StretchImage;
            this.pictureBoxCircul.TabIndex = 13;
            this.pictureBoxCircul.TabStop = false;
            this.pictureBoxCircul.Click += new System.EventHandler(this.pictureBoxCircul_Click);
            // 
            // pictureBox1
            // 
            this.pictureBox1.Image = global::WiiBalanceWalker.Properties.Resources.unit_circle_labelled_with_quadrantal_angles_and_values_vintage_illustration_vector;
            this.pictureBox1.Location = new System.Drawing.Point(214, 60);
            this.pictureBox1.Name = "pictureBox1";
            this.pictureBox1.Size = new System.Drawing.Size(285, 264);
            this.pictureBox1.SizeMode = System.Windows.Forms.PictureBoxSizeMode.StretchImage;
            this.pictureBox1.TabIndex = 0;
            this.pictureBox1.TabStop = false;
            this.pictureBox1.Click += new System.EventHandler(this.pictureBox1_Click);
            // 
            // comboBox1
            // 
            this.comboBox1.FormattingEnabled = true;
            this.comboBox1.Items.AddRange(new object[] {
            "COM1",
            "COM2",
            "COM3",
            "COM4",
            "COM5",
            "COM6",
            "COM7",
            "COM8",
            "COM9",
            "COM10",
            "COM11",
            "COM12"});
            this.comboBox1.Location = new System.Drawing.Point(579, 139);
            this.comboBox1.Name = "comboBox1";
            this.comboBox1.Size = new System.Drawing.Size(108, 28);
            this.comboBox1.TabIndex = 16;
            this.comboBox1.Visible = false;
            this.comboBox1.SelectedIndexChanged += new System.EventHandler(this.comboBox1_SelectedIndexChanged);
            // 
            // label1
            // 
            this.label1.AutoSize = true;
            this.label1.Location = new System.Drawing.Point(579, 97);
            this.label1.Name = "label1";
            this.label1.Size = new System.Drawing.Size(110, 20);
            this.label1.TabIndex = 17;
            this.label1.Text = "Не подключен";
            this.label1.Visible = false;
            this.label1.Click += new System.EventHandler(this.label1_Click);
            // 
            // label2
            // 
            this.label2.AutoSize = true;
            this.label2.Location = new System.Drawing.Point(505, 97);
            this.label2.Name = "label2";
            this.label2.Size = new System.Drawing.Size(68, 20);
            this.label2.TabIndex = 18;
            this.label2.Text = "COM port";
            this.label2.Visible = false;
            // 
            // panel1
            // 
            this.panel1.Anchor = System.Windows.Forms.AnchorStyles.Left;
            this.panel1.AutoSize = true;
            this.panel1.AutoSizeMode = System.Windows.Forms.AutoSizeMode.GrowAndShrink;
            this.panel1.BackColor = System.Drawing.Color.Indigo;
            this.panel1.Controls.Add(this.button1);
            this.panel1.Location = new System.Drawing.Point(0, -1);
            this.panel1.Name = "panel1";
            this.panel1.Size = new System.Drawing.Size(703, 38);
            this.panel1.TabIndex = 19;
            // 
            // button1
            // 
            this.button1.Location = new System.Drawing.Point(665, 11);
            this.button1.Name = "button1";
            this.button1.Size = new System.Drawing.Size(35, 24);
            this.button1.TabIndex = 0;
            this.button1.Text = "X";
            this.button1.UseVisualStyleBackColor = true;
            this.button1.Click += new System.EventHandler(this.button1_Click);
            // 
            // button2
            // 
            this.button2.Location = new System.Drawing.Point(12, 298);
            this.button2.Name = "button2";
            this.button2.Size = new System.Drawing.Size(105, 40);
            this.button2.TabIndex = 20;
            this.button2.Text = "Контроль";
            this.button2.UseVisualStyleBackColor = true;
            this.button2.Click += new System.EventHandler(this.button2_Click);
            // 
            // BOSGame
            // 
            this.AutoScaleDimensions = new System.Drawing.SizeF(8F, 20F);
            this.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
            this.AutoSize = true;
            this.BackColor = System.Drawing.Color.DarkViolet;
            this.BackgroundImageLayout = System.Windows.Forms.ImageLayout.None;
            this.ClientSize = new System.Drawing.Size(706, 580);
            this.Controls.Add(this.button2);
            this.Controls.Add(this.panel1);
            this.Controls.Add(this.label2);
            this.Controls.Add(this.label1);
            this.Controls.Add(this.comboBox1);
            this.Controls.Add(this.pictureBoxVertical);
            this.Controls.Add(this.pictureBoxHorisontal);
            this.Controls.Add(this.pictureBoxCircul);
            this.Controls.Add(this.offButton);
            this.Controls.Add(this.onButton);
            this.Controls.Add(this.pictureBox1);
            this.Font = new System.Drawing.Font("Impact", 8F, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, ((byte)(204)));
            this.FormBorderStyle = System.Windows.Forms.FormBorderStyle.None;
            this.Name = "BOSGame";
            this.Text = "BOSGame";
            this.Load += new System.EventHandler(this.BOSGame_Load);
            ((System.ComponentModel.ISupportInitialize)(this.pictureBoxVertical)).EndInit();
            ((System.ComponentModel.ISupportInitialize)(this.pictureBoxHorisontal)).EndInit();
            ((System.ComponentModel.ISupportInitialize)(this.pictureBoxCircul)).EndInit();
            ((System.ComponentModel.ISupportInitialize)(this.pictureBox1)).EndInit();
            this.panel1.ResumeLayout(false);
            this.ResumeLayout(false);
            this.PerformLayout();

        }

        #endregion

        private System.Windows.Forms.PictureBox pictureBox1;
        private System.Windows.Forms.Timer timer1;
        private System.Windows.Forms.FolderBrowserDialog folderBrowserDialog1;
        private System.Windows.Forms.PictureBox pictureBoxVertical;
        private System.Windows.Forms.PictureBox pictureBoxHorisontal;
        private System.Windows.Forms.PictureBox pictureBoxCircul;
        private System.Windows.Forms.Button offButton;
        private System.Windows.Forms.Button onButton;
        private System.IO.Ports.SerialPort serialPort1;
        private System.Windows.Forms.ComboBox comboBox1;
        private System.Windows.Forms.Label label1;
        private System.Windows.Forms.Label label2;
        private System.Windows.Forms.Panel panel1;
        private System.Windows.Forms.Button button1;
        private System.Windows.Forms.Button button2;
    }
}
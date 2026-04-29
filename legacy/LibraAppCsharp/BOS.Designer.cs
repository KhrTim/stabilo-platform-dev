namespace WiiBalanceWalker
{
    partial class BOS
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
            System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(BOS));
            this.splitter1 = new System.Windows.Forms.Splitter();
            this.button1 = new System.Windows.Forms.Button();
            this.timer1 = new System.Windows.Forms.Timer(this.components);
            this.timer2 = new System.Windows.Forms.Timer(this.components);
            this.textBox1 = new System.Windows.Forms.TextBox();
            this.label1 = new System.Windows.Forms.Label();
            this.textBox2 = new System.Windows.Forms.TextBox();
            this.textBox3 = new System.Windows.Forms.TextBox();
            this.textBox4 = new System.Windows.Forms.TextBox();
            this.textBox5 = new System.Windows.Forms.TextBox();
            this.CentrOpen = new System.Windows.Forms.TextBox();
            this.SOpen = new System.Windows.Forms.TextBox();
            this.LeghtOpen = new System.Windows.Forms.TextBox();
            this.LeghtClosed = new System.Windows.Forms.TextBox();
            this.SClosed = new System.Windows.Forms.TextBox();
            this.CentrClosed = new System.Windows.Forms.TextBox();
            this.textBox9 = new System.Windows.Forms.TextBox();
            this.textBox10 = new System.Windows.Forms.TextBox();
            this.textBox11 = new System.Windows.Forms.TextBox();
            this.button2 = new System.Windows.Forms.Button();
            this.timer3 = new System.Windows.Forms.Timer(this.components);
            this.timer4 = new System.Windows.Forms.Timer(this.components);
            this.LabelmeanX = new System.Windows.Forms.Label();
            this.LabelmeanY = new System.Windows.Forms.Label();
            this.elipseX = new System.Windows.Forms.Label();
            this.elipseY = new System.Windows.Forms.Label();
            this.button3 = new System.Windows.Forms.Button();
            this.pictureBox3 = new System.Windows.Forms.PictureBox();
            this.pictureBox2 = new System.Windows.Forms.PictureBox();
            this.pictureBox1 = new System.Windows.Forms.PictureBox();
            this.panel1 = new System.Windows.Forms.Panel();
            this.button4 = new System.Windows.Forms.Button();
            this.button5 = new System.Windows.Forms.Button();
            this.button6 = new System.Windows.Forms.Button();
            ((System.ComponentModel.ISupportInitialize)(this.pictureBox3)).BeginInit();
            ((System.ComponentModel.ISupportInitialize)(this.pictureBox2)).BeginInit();
            ((System.ComponentModel.ISupportInitialize)(this.pictureBox1)).BeginInit();
            this.panel1.SuspendLayout();
            this.SuspendLayout();
            // 
            // splitter1
            // 
            this.splitter1.Location = new System.Drawing.Point(0, 0);
            this.splitter1.Margin = new System.Windows.Forms.Padding(3, 2, 3, 2);
            this.splitter1.Name = "splitter1";
            this.splitter1.Size = new System.Drawing.Size(3, 708);
            this.splitter1.TabIndex = 1;
            this.splitter1.TabStop = false;
            // 
            // button1
            // 
            this.button1.ForeColor = System.Drawing.Color.Indigo;
            this.button1.Location = new System.Drawing.Point(35, 550);
            this.button1.Margin = new System.Windows.Forms.Padding(3, 2, 3, 2);
            this.button1.Name = "button1";
            this.button1.Size = new System.Drawing.Size(293, 62);
            this.button1.TabIndex = 4;
            this.button1.Text = "Начать тестирование с окрытими глазами";
            this.button1.UseVisualStyleBackColor = true;
            this.button1.Click += new System.EventHandler(this.button1_Click);
            // 
            // timer1
            // 
            this.timer1.Tick += new System.EventHandler(this.timer1_Tick);
            // 
            // timer2
            // 
            this.timer2.Interval = 10000;
            this.timer2.Tick += new System.EventHandler(this.timer2_Tick);
            // 
            // textBox1
            // 
            this.textBox1.Location = new System.Drawing.Point(447, 416);
            this.textBox1.Margin = new System.Windows.Forms.Padding(3, 2, 3, 2);
            this.textBox1.Name = "textBox1";
            this.textBox1.Size = new System.Drawing.Size(89, 27);
            this.textBox1.TabIndex = 6;
            this.textBox1.Visible = false;
            this.textBox1.TextChanged += new System.EventHandler(this.textBox1_TextChanged);
            // 
            // label1
            // 
            this.label1.AutoSize = true;
            this.label1.Location = new System.Drawing.Point(835, 433);
            this.label1.Name = "label1";
            this.label1.Size = new System.Drawing.Size(15, 20);
            this.label1.TabIndex = 7;
            this.label1.Text = "1";
            // 
            // textBox2
            // 
            this.textBox2.Location = new System.Drawing.Point(437, 522);
            this.textBox2.Margin = new System.Windows.Forms.Padding(3, 2, 3, 2);
            this.textBox2.Name = "textBox2";
            this.textBox2.Size = new System.Drawing.Size(89, 27);
            this.textBox2.TabIndex = 8;
            this.textBox2.WordWrap = false;
            // 
            // textBox3
            // 
            this.textBox3.ForeColor = System.Drawing.Color.Indigo;
            this.textBox3.Location = new System.Drawing.Point(35, 409);
            this.textBox3.Margin = new System.Windows.Forms.Padding(3, 2, 3, 2);
            this.textBox3.Name = "textBox3";
            this.textBox3.Size = new System.Drawing.Size(89, 27);
            this.textBox3.TabIndex = 9;
            this.textBox3.Text = "Центр";
            // 
            // textBox4
            // 
            this.textBox4.ForeColor = System.Drawing.Color.Indigo;
            this.textBox4.Location = new System.Drawing.Point(35, 459);
            this.textBox4.Margin = new System.Windows.Forms.Padding(3, 2, 3, 2);
            this.textBox4.Name = "textBox4";
            this.textBox4.Size = new System.Drawing.Size(89, 27);
            this.textBox4.TabIndex = 10;
            this.textBox4.Text = "Длина";
            // 
            // textBox5
            // 
            this.textBox5.ForeColor = System.Drawing.Color.Indigo;
            this.textBox5.Location = new System.Drawing.Point(35, 510);
            this.textBox5.Margin = new System.Windows.Forms.Padding(3, 2, 3, 2);
            this.textBox5.Name = "textBox5";
            this.textBox5.Size = new System.Drawing.Size(89, 27);
            this.textBox5.TabIndex = 11;
            this.textBox5.Text = "Площадь";
            // 
            // CentrOpen
            // 
            this.CentrOpen.Location = new System.Drawing.Point(239, 409);
            this.CentrOpen.Margin = new System.Windows.Forms.Padding(3, 2, 3, 2);
            this.CentrOpen.Name = "CentrOpen";
            this.CentrOpen.Size = new System.Drawing.Size(89, 27);
            this.CentrOpen.TabIndex = 12;
            // 
            // SOpen
            // 
            this.SOpen.Location = new System.Drawing.Point(239, 510);
            this.SOpen.Margin = new System.Windows.Forms.Padding(3, 2, 3, 2);
            this.SOpen.Name = "SOpen";
            this.SOpen.Size = new System.Drawing.Size(89, 27);
            this.SOpen.TabIndex = 13;
            // 
            // LeghtOpen
            // 
            this.LeghtOpen.Location = new System.Drawing.Point(239, 459);
            this.LeghtOpen.Margin = new System.Windows.Forms.Padding(3, 2, 3, 2);
            this.LeghtOpen.Name = "LeghtOpen";
            this.LeghtOpen.Size = new System.Drawing.Size(89, 27);
            this.LeghtOpen.TabIndex = 14;
            // 
            // LeghtClosed
            // 
            this.LeghtClosed.Location = new System.Drawing.Point(783, 456);
            this.LeghtClosed.Margin = new System.Windows.Forms.Padding(3, 2, 3, 2);
            this.LeghtClosed.Name = "LeghtClosed";
            this.LeghtClosed.Size = new System.Drawing.Size(89, 27);
            this.LeghtClosed.TabIndex = 21;
            // 
            // SClosed
            // 
            this.SClosed.Location = new System.Drawing.Point(783, 507);
            this.SClosed.Margin = new System.Windows.Forms.Padding(3, 2, 3, 2);
            this.SClosed.Name = "SClosed";
            this.SClosed.Size = new System.Drawing.Size(89, 27);
            this.SClosed.TabIndex = 20;
            this.SClosed.TextChanged += new System.EventHandler(this.SClosed_TextChanged);
            // 
            // CentrClosed
            // 
            this.CentrClosed.Location = new System.Drawing.Point(783, 407);
            this.CentrClosed.Margin = new System.Windows.Forms.Padding(3, 2, 3, 2);
            this.CentrClosed.Name = "CentrClosed";
            this.CentrClosed.Size = new System.Drawing.Size(89, 27);
            this.CentrClosed.TabIndex = 19;
            // 
            // textBox9
            // 
            this.textBox9.ForeColor = System.Drawing.Color.Indigo;
            this.textBox9.Location = new System.Drawing.Point(571, 513);
            this.textBox9.Margin = new System.Windows.Forms.Padding(3, 2, 3, 2);
            this.textBox9.Name = "textBox9";
            this.textBox9.Size = new System.Drawing.Size(89, 27);
            this.textBox9.TabIndex = 18;
            this.textBox9.Text = "Площадь";
            // 
            // textBox10
            // 
            this.textBox10.ForeColor = System.Drawing.Color.Indigo;
            this.textBox10.Location = new System.Drawing.Point(571, 462);
            this.textBox10.Margin = new System.Windows.Forms.Padding(3, 2, 3, 2);
            this.textBox10.Name = "textBox10";
            this.textBox10.Size = new System.Drawing.Size(89, 27);
            this.textBox10.TabIndex = 17;
            this.textBox10.Text = "Длина";
            // 
            // textBox11
            // 
            this.textBox11.ForeColor = System.Drawing.Color.Indigo;
            this.textBox11.Location = new System.Drawing.Point(571, 413);
            this.textBox11.Margin = new System.Windows.Forms.Padding(3, 2, 3, 2);
            this.textBox11.Name = "textBox11";
            this.textBox11.Size = new System.Drawing.Size(89, 27);
            this.textBox11.TabIndex = 16;
            this.textBox11.Text = "Центр";
            // 
            // button2
            // 
            this.button2.ForeColor = System.Drawing.Color.Indigo;
            this.button2.Location = new System.Drawing.Point(571, 553);
            this.button2.Margin = new System.Windows.Forms.Padding(3, 2, 3, 2);
            this.button2.Name = "button2";
            this.button2.Size = new System.Drawing.Size(301, 57);
            this.button2.TabIndex = 22;
            this.button2.Text = "Начать тестирование с закрытыми глазами";
            this.button2.UseVisualStyleBackColor = true;
            this.button2.Click += new System.EventHandler(this.button2_Click);
            // 
            // timer3
            // 
            this.timer3.Tick += new System.EventHandler(this.timer3_Tick);
            // 
            // timer4
            // 
            this.timer4.Interval = 10000;
            this.timer4.Tick += new System.EventHandler(this.timer4_Tick);
            // 
            // LabelmeanX
            // 
            this.LabelmeanX.AutoSize = true;
            this.LabelmeanX.ForeColor = System.Drawing.SystemColors.ButtonHighlight;
            this.LabelmeanX.Location = new System.Drawing.Point(368, 416);
            this.LabelmeanX.Name = "LabelmeanX";
            this.LabelmeanX.Size = new System.Drawing.Size(52, 20);
            this.LabelmeanX.TabIndex = 23;
            this.LabelmeanX.Text = "meanX";
            this.LabelmeanX.Visible = false;
            // 
            // LabelmeanY
            // 
            this.LabelmeanY.AutoSize = true;
            this.LabelmeanY.ForeColor = System.Drawing.SystemColors.ButtonHighlight;
            this.LabelmeanY.Location = new System.Drawing.Point(364, 459);
            this.LabelmeanY.Name = "LabelmeanY";
            this.LabelmeanY.Size = new System.Drawing.Size(53, 20);
            this.LabelmeanY.TabIndex = 24;
            this.LabelmeanY.Text = "meanY";
            this.LabelmeanY.Visible = false;
            // 
            // elipseX
            // 
            this.elipseX.AutoSize = true;
            this.elipseX.ForeColor = System.Drawing.SystemColors.ButtonHighlight;
            this.elipseX.Location = new System.Drawing.Point(362, 500);
            this.elipseX.Name = "elipseX";
            this.elipseX.Size = new System.Drawing.Size(56, 20);
            this.elipseX.TabIndex = 25;
            this.elipseX.Text = "elipseX";
            this.elipseX.Visible = false;
            // 
            // elipseY
            // 
            this.elipseY.AutoSize = true;
            this.elipseY.ForeColor = System.Drawing.SystemColors.ButtonHighlight;
            this.elipseY.Location = new System.Drawing.Point(363, 529);
            this.elipseY.Name = "elipseY";
            this.elipseY.Size = new System.Drawing.Size(57, 20);
            this.elipseY.TabIndex = 26;
            this.elipseY.Text = "elipseY";
            this.elipseY.Visible = false;
            // 
            // button3
            // 
            this.button3.ForeColor = System.Drawing.Color.Indigo;
            this.button3.Location = new System.Drawing.Point(396, 591);
            this.button3.Margin = new System.Windows.Forms.Padding(3, 2, 3, 2);
            this.button3.Name = "button3";
            this.button3.Size = new System.Drawing.Size(130, 92);
            this.button3.TabIndex = 27;
            this.button3.Text = "Метод главных комронентов";
            this.button3.UseVisualStyleBackColor = true;
            this.button3.Visible = false;
            this.button3.Click += new System.EventHandler(this.button3_Click);
            // 
            // pictureBox3
            // 
            this.pictureBox3.Image = global::WiiBalanceWalker.Properties.Resources._17_178880_arrow_circ;
            this.pictureBox3.Location = new System.Drawing.Point(366, 91);
            this.pictureBox3.Margin = new System.Windows.Forms.Padding(3, 2, 3, 2);
            this.pictureBox3.Name = "pictureBox3";
            this.pictureBox3.Size = new System.Drawing.Size(184, 288);
            this.pictureBox3.SizeMode = System.Windows.Forms.PictureBoxSizeMode.Zoom;
            this.pictureBox3.TabIndex = 28;
            this.pictureBox3.TabStop = false;
            this.pictureBox3.Click += new System.EventHandler(this.pictureBox3_Click);
            // 
            // pictureBox2
            // 
            this.pictureBox2.BackColor = System.Drawing.SystemColors.Control;
            this.pictureBox2.Image = ((System.Drawing.Image)(resources.GetObject("pictureBox2.Image")));
            this.pictureBox2.Location = new System.Drawing.Point(571, 91);
            this.pictureBox2.Margin = new System.Windows.Forms.Padding(3, 2, 3, 2);
            this.pictureBox2.Name = "pictureBox2";
            this.pictureBox2.Size = new System.Drawing.Size(301, 288);
            this.pictureBox2.SizeMode = System.Windows.Forms.PictureBoxSizeMode.Zoom;
            this.pictureBox2.TabIndex = 15;
            this.pictureBox2.TabStop = false;
            this.pictureBox2.Click += new System.EventHandler(this.pictureBox2_Click);
            // 
            // pictureBox1
            // 
            this.pictureBox1.Anchor = ((System.Windows.Forms.AnchorStyles)((((System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Bottom) 
            | System.Windows.Forms.AnchorStyles.Left) 
            | System.Windows.Forms.AnchorStyles.Right)));
            this.pictureBox1.BackColor = System.Drawing.SystemColors.Control;
            this.pictureBox1.Location = new System.Drawing.Point(35, 91);
            this.pictureBox1.Margin = new System.Windows.Forms.Padding(3, 2, 3, 2);
            this.pictureBox1.Name = "pictureBox1";
            this.pictureBox1.Size = new System.Drawing.Size(301, 288);
            this.pictureBox1.TabIndex = 5;
            this.pictureBox1.TabStop = false;
            this.pictureBox1.LoadCompleted += new System.ComponentModel.AsyncCompletedEventHandler(this.pictureBox1_LoadCompleted);
            this.pictureBox1.Click += new System.EventHandler(this.pictureBox1_Click);
            // 
            // panel1
            // 
            this.panel1.BackColor = System.Drawing.Color.Indigo;
            this.panel1.Controls.Add(this.button4);
            this.panel1.Location = new System.Drawing.Point(0, 0);
            this.panel1.Name = "panel1";
            this.panel1.Size = new System.Drawing.Size(906, 66);
            this.panel1.TabIndex = 29;
            // 
            // button4
            // 
            this.button4.ForeColor = System.Drawing.Color.DarkSlateBlue;
            this.button4.Location = new System.Drawing.Point(839, 12);
            this.button4.Name = "button4";
            this.button4.Size = new System.Drawing.Size(42, 32);
            this.button4.TabIndex = 0;
            this.button4.Text = "X";
            this.button4.UseVisualStyleBackColor = true;
            this.button4.Click += new System.EventHandler(this.button4_Click);
            // 
            // button5
            // 
            this.button5.Location = new System.Drawing.Point(45, 635);
            this.button5.Name = "button5";
            this.button5.Size = new System.Drawing.Size(263, 36);
            this.button5.TabIndex = 30;
            this.button5.Text = "Вызов";
            this.button5.UseVisualStyleBackColor = true;
            this.button5.Click += new System.EventHandler(this.button5_Click);
            // 
            // button6
            // 
            this.button6.Location = new System.Drawing.Point(692, 429);
            this.button6.Name = "button6";
            this.button6.Size = new System.Drawing.Size(75, 23);
            this.button6.TabIndex = 31;
            this.button6.Text = "button6";
            this.button6.UseVisualStyleBackColor = true;
            this.button6.Click += new System.EventHandler(this.button6_Click);
            // 
            // BOS
            // 
            this.AutoScaleDimensions = new System.Drawing.SizeF(8F, 20F);
            this.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
            this.BackColor = System.Drawing.Color.DarkOrchid;
            this.BackgroundImageLayout = System.Windows.Forms.ImageLayout.Center;
            this.ClientSize = new System.Drawing.Size(903, 708);
            this.Controls.Add(this.button6);
            this.Controls.Add(this.button5);
            this.Controls.Add(this.panel1);
            this.Controls.Add(this.pictureBox3);
            this.Controls.Add(this.button3);
            this.Controls.Add(this.elipseY);
            this.Controls.Add(this.elipseX);
            this.Controls.Add(this.LabelmeanY);
            this.Controls.Add(this.LabelmeanX);
            this.Controls.Add(this.button2);
            this.Controls.Add(this.LeghtClosed);
            this.Controls.Add(this.SClosed);
            this.Controls.Add(this.CentrClosed);
            this.Controls.Add(this.textBox9);
            this.Controls.Add(this.textBox10);
            this.Controls.Add(this.textBox11);
            this.Controls.Add(this.pictureBox2);
            this.Controls.Add(this.LeghtOpen);
            this.Controls.Add(this.SOpen);
            this.Controls.Add(this.CentrOpen);
            this.Controls.Add(this.textBox5);
            this.Controls.Add(this.textBox4);
            this.Controls.Add(this.textBox3);
            this.Controls.Add(this.textBox2);
            this.Controls.Add(this.label1);
            this.Controls.Add(this.textBox1);
            this.Controls.Add(this.pictureBox1);
            this.Controls.Add(this.button1);
            this.Controls.Add(this.splitter1);
            this.Font = new System.Drawing.Font("Impact", 8F, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, ((byte)(204)));
            this.ForeColor = System.Drawing.Color.DarkViolet;
            this.FormBorderStyle = System.Windows.Forms.FormBorderStyle.None;
            this.Margin = new System.Windows.Forms.Padding(3, 2, 3, 2);
            this.Name = "BOS";
            this.ShowIcon = false;
            this.Text = "BOS";
            this.TransparencyKey = System.Drawing.Color.FromArgb(((int)(((byte)(0)))), ((int)(((byte)(0)))), ((int)(((byte)(192)))));
            this.Load += new System.EventHandler(this.CreateXY);
            ((System.ComponentModel.ISupportInitialize)(this.pictureBox3)).EndInit();
            ((System.ComponentModel.ISupportInitialize)(this.pictureBox2)).EndInit();
            ((System.ComponentModel.ISupportInitialize)(this.pictureBox1)).EndInit();
            this.panel1.ResumeLayout(false);
            this.ResumeLayout(false);
            this.PerformLayout();

        }

        #endregion
        private System.Windows.Forms.Splitter splitter1;
        private System.Windows.Forms.Button button1;
        private System.Windows.Forms.Timer timer1;
        private System.Windows.Forms.Timer timer2;
        private System.Windows.Forms.PictureBox pictureBox1;
        private System.Windows.Forms.TextBox textBox1;
        public System.Windows.Forms.Label label1;
        private System.Windows.Forms.TextBox textBox2;
        private System.Windows.Forms.TextBox textBox3;
        private System.Windows.Forms.TextBox textBox4;
        private System.Windows.Forms.TextBox textBox5;
        private System.Windows.Forms.TextBox CentrOpen;
        private System.Windows.Forms.TextBox SOpen;
        private System.Windows.Forms.TextBox LeghtOpen;
        private System.Windows.Forms.TextBox LeghtClosed;
        private System.Windows.Forms.TextBox SClosed;
        private System.Windows.Forms.TextBox CentrClosed;
        private System.Windows.Forms.TextBox textBox9;
        private System.Windows.Forms.TextBox textBox10;
        private System.Windows.Forms.TextBox textBox11;
        private System.Windows.Forms.PictureBox pictureBox2;
        private System.Windows.Forms.Button button2;
        private System.Windows.Forms.Timer timer3;
        private System.Windows.Forms.Timer timer4;
        private System.Windows.Forms.Label LabelmeanX;
        private System.Windows.Forms.Label LabelmeanY;
        private System.Windows.Forms.Label elipseX;
        private System.Windows.Forms.Label elipseY;
        private System.Windows.Forms.Button button3;
        private System.Windows.Forms.PictureBox pictureBox3;
        private System.Windows.Forms.Panel panel1;
        private System.Windows.Forms.Button button4;
        private System.Windows.Forms.Button button5;
        private System.Windows.Forms.Button button6;
    }
}
using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Data;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.IO.Ports;
using System.Linq;
using System.Reflection.Emit;
using System.Text;
using System.Threading.Tasks;
using System.Windows.Forms;
using System.Windows.Forms;

namespace WiiBalanceWalker
{
    public partial class BOSGame : Form
    {
        public int label_brX { get; set; }
        public int label_brY { get; set; }
        public BOSGame()
        {

            InitializeComponent();
            try
            {
                serialPort1.Open();
                label1.Text = serialPort1.PortName;
            }
            catch { }
            ////InitializeComponent();

            //// Создаем кнопку
            //Button roundButton = new Button();
            //roundButton.Text = "Круглая кнопка";
            //roundButton.Size = new Size(10, 10); // Размер кнопки (квадратная, чтобы получился круг)
            //roundButton.Location = new Point(50, 50); // Позиция кнопки на форме
            //roundButton.FlatStyle = FlatStyle.Flat; // Убираем стандартный стиль кнопки
            //roundButton.FlatAppearance.BorderSize = 0; // Убираем границу
            //roundButton.BackColor = Color.LightBlue; // Цвет фона кнопки
            //roundButton.ForeColor = Color.White; // Цвет текста

            //// Делаем кнопку круглой
            //GraphicsPath path = new GraphicsPath();
            //path.AddEllipse(0, 0, roundButton.Width, roundButton.Height);
            //roundButton.Region = new Region(path);

            //// Добавляем кнопку на форму
            //this.Controls.Add(roundButton);
           // InitializeSerialPort();
        }
        private void Drawbalance()
        {
            {

                FormMain rx = new FormMain();
           
                Random random = new Random();
                int min = 1;
                int max = 100;
                int randomNumber = random.Next(min, max);
                //int X = Convert.ToInt32(PubliucX.coordinateXeverlasting);
                //int Y = Convert.ToInt32(PubliucX.coordinateYeverlasting);
                int X = label_brX;
                int Y = label_brY;
                // var Y = random.Next(min, max);
                //var X = random.Next(min, max);
                // summa = Convert.ToDouble(textBox2.Text);
                //string TT = FormMain.label_brY.Text;

                var x11 = rx.label_brX.Text;
                //int X = Convert.ToInt32(33);
                // int Y =Convert.ToInt32(2);
                using (Graphics g = this.pictureBox1.CreateGraphics())
                {
                    Pen pen = new Pen(Color.Red); // Черная линия
                    Pen penback = new Pen(Color.Black);                               // Рисуем линию от точки (0, 0) до ширины PictureBox
                    g.Clear(Color.White);
                
                 //   g.DrawEllipse(pen, -Convert.ToInt32(elipsX * ks), -Convert.ToInt32(elipsY * ks), 2 * Convert.ToInt32(elipsX * ks), 2 * Convert.ToInt32(elipsY * ks));//x
                    int alow = (this.pictureBox1.Width / 2);
                    int alow2 = (this.pictureBox1.Height / 2);
                    
                    g.TranslateTransform(alow, alow2);
                    g.RotateTransform(Convert.ToInt32(-180f));
                    g.DrawEllipse(penback, -15, -15, 30, 30);
                    g.DrawLine(penback, -100, 0, 100, 0);//x
                    g.DrawLine(penback, 0, -100, 0, 100);//x
                    g.DrawLine(pen, PubliucX.coordinateX0everlasting, PubliucX.coordinateY0everlasting, X, Y);//x
                    float radius = 10;
                    float rectX = X - radius;
                    float rectY = Y - radius;
                    float diameter = radius * 2;

                   // g.Graphics.FillEllipse(brush, rectX, rectY, diameter, diameter);
                    g.DrawEllipse(pen, rectX, rectY, diameter, diameter);
                }
                PubliucX.DataXeverlasting[PubliucX.idexForMassiveeverlasting] = Convert.ToInt32(PubliucX.coordinateXeverlasting);
                PubliucX.DataYeverlasting[PubliucX.idexForMassiveeverlasting] = Convert.ToInt32(PubliucX.coordinateYeverlasting);
                PubliucX.idexForMassiveeverlasting++;
                PubliucX.coordinateX0everlasting = Convert.ToInt32(PubliucX.coordinateXeverlasting);
                PubliucX.coordinateY0everlasting = Convert.ToInt32(PubliucX.coordinateYeverlasting);
            }

        }

        private void timer1_Tick(object sender, EventArgs e)
        {
            Drawbalance();
        
            }

        private void pictureBoxCircul_Click(object sender, EventArgs e)
        {
            if  (label1.Text != "Не подключен")
                    {
                serialPort1.Write("C");
            }
            serialPort1.Write("C");
        }

        private void offButton_Click(object sender, EventArgs e)
        {
            if (label1.Text != "Не подключен")
                    {
                serialPort1.Write("B");
            }
            serialPort1.Write("B");
        }

        private void pictureBoxHorisontal_Click(object sender, EventArgs e)
        {
            if (label1.Text != "Не подключен")
                    {
                serialPort1.Write("L");
            }
            serialPort1.Write("L");
        }

        private void onButton_Click(object sender, EventArgs e)
        {
            if (label1.Text != "Не подключен")
            {
                serialPort1.Write("M");
            }

           // onButton.Text = label_brX;
            serialPort1.Write("M");
        }
        private void InitializeSerialPort()
        {
            serialPort1.PortName = "COM5";
            serialPort1.BaudRate = 9600;
            serialPort1.Parity = Parity.None;
            serialPort1.DataBits = 8;
            serialPort1.StopBits = StopBits.One;
            serialPort1.Handshake = Handshake.None;

            // Обработка ошибок
            try
            {
                if (!serialPort1.IsOpen)
                {
                    serialPort1.Open();
                    serialPort1.Write("M");
                }
            }
            catch (UnauthorizedAccessException ex)
            {
                MessageBox.Show($"Ошибка доступа: {ex.Message}\nЗапустите приложение от имени администратора");
            }
            catch (Exception ex)
            {
                MessageBox.Show($"Ошибка: {ex.Message}");
            }
        }
        private void pictureBoxVertical_Click(object sender, EventArgs e)
        {
            if (label1.Text != "Не подключен")
                    {
                serialPort1.Write("M");
            }
            serialPort1.Write("M");
            
        }

        private void BOSGame_Load(object sender, EventArgs e)
        {

        }

        private void comboBox1_SelectedIndexChanged(object sender, EventArgs e)
        {

            
            serialPort1.PortName=comboBox1.Text;
            try
            {
                serialPort1.Open();
                label1.Text = serialPort1.PortName;
            }
            catch { }
            label1.Text = serialPort1.PortName;
        }

        private void label1_Click(object sender, EventArgs e)
        {
           //label1.Text = serialPort1.PortName;
        }

        private void pictureBox1_Click(object sender, EventArgs e)
        {

        }

        private void button2_Click(object sender, EventArgs e)
        {

            // Путь к интерпретатору Python (может потребоваться полный путь)
            string pythonPath = "C:\\My project (3)\\.ven\\Scripts\\python.exe"; // или "python3" на Linux/Mac

            // Путь к Python скрипту C:\My project (3)\.ven\Scripts\python.exe
            string scriptPath = "C:\\Users\\Admin\\Desktop\\progi\\Питон\\webtest.py";
            //C:\Users\Admin\Desktop\progi\Питон\webtest.py 

            // Аргументы для Python скрипта (если нужны)
            string scriptArgs = "arg1 arg2";

            // Создаем процесс для выполнения Python скрипта
            ProcessStartInfo start = new ProcessStartInfo
            {
                FileName = pythonPath,
                Arguments = $"{scriptPath} {scriptArgs}",
                UseShellExecute = false,
                RedirectStandardOutput = true,
                RedirectStandardError = true,
                CreateNoWindow = true
            };

            using (Process process = Process.Start(start))
            {
                using (System.IO.StreamReader reader = process.StandardOutput)
                {
                    // Читаем вывод Python скрипта
                    string result = reader.ReadToEnd();
                    Console.WriteLine("Результат выполнения Python скрипта:");
                    Console.WriteLine(result);
                }

                using (System.IO.StreamReader reader = process.StandardError)
                {
                    // Читаем ошибки (если есть)
                    string errors = reader.ReadToEnd();
                    if (!string.IsNullOrEmpty(errors))
                    {
                        Console.WriteLine("Ошибки:");
                        Console.WriteLine(errors);
                    }
                }

                process.WaitForExit();
            }
        }

        private void button1_Click(object sender, EventArgs e)
        {
            this.Close();
        }
    }
}

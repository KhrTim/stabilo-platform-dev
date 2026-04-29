using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Data;
using System.Drawing;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using System.Windows.Forms;
using WiimoteLib;
using static System.Windows.Forms.VisualStyles.VisualStyleElement;
using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Data;
using System.Data.SqlClient;
using System.Drawing;
using System.Globalization;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using System.Windows.Forms;
using System.Windows.Forms.DataVisualization.Charting;
using static System.Windows.Forms.VisualStyles.VisualStyleElement;
using Point = System.Drawing.Point;
using WiimoteLib;
using MathNet;
using MathNet.Numerics.LinearAlgebra;
using MathNet.Numerics.LinearAlgebra.Double;
using MathNet.Numerics.Statistics;
using static System.Windows.Forms.VisualStyles.VisualStyleElement.ToolTip;
using System;
using System.Drawing;
using System.Linq;
using System.Windows.Forms;
using System.Diagnostics;


namespace WiiBalanceWalker
{
    public partial class BOS : Form
    {
        ActionList actionList = new ActionList();
        Wiimote wiiDevice = new Wiimote();

        ViewOutputIntface presenter = new BOS_Presenter();

        public BOS()
        {
            InitializeComponent();
            this.Load += LoadEvent;
             CreateXY();
            this.BackColor = Color.AliceBlue;
                this.pictureBox1.BackColor = Color.White;
            this.pictureBox2.BackColor = Color.White;

    
        }

        private void LoadEvent(object sender, EventArgs e)
        {
            
        }
        private void CreateXY()
        {
            using (Graphics g = this.pictureBox1.CreateGraphics())
            {

                Pen pen = new Pen(Color.Black); // Черная линия
                                                // Рисуем линию от точки (0, 0) до ширины PictureBox
                int alow = (this.pictureBox1.Width / 2);
                int alow2 = (this.pictureBox1.Height / 2);
                g.DrawLine(pen, 0, 0 + alow2, alow + this.pictureBox1.Width, alow2);//x
                g.DrawLine(pen, alow, 0, alow, this.pictureBox1.Height);//y
                g.DrawLine(pen, 0, 0 + alow2, alow + this.pictureBox1.Width, alow2);//x
                g.DrawLine(pen, 0, 0, 0, this.pictureBox1.Height);//top
                g.DrawLine(pen, 0, 0, this.pictureBox1.Width, 0);//left
                g.DrawLine(pen, 0, this.pictureBox1.Height - 1, this.pictureBox1.Width-1, this.pictureBox1.Height-1);//buttom
                g.DrawLine(pen, this.pictureBox1.Width-1, 0, this.pictureBox1.Width-1, this.pictureBox1.Height-1);//right

            }
        }
        private void CreateXYClosed()
        {
            using (Graphics g = this.pictureBox2.CreateGraphics())
            {

                Pen pen = new Pen(Color.Black); // Черная линия
                                                // Рисуем линию от точки (0, 0) до ширины PictureBox
                int alow = (this.pictureBox1.Width / 2);
                int alow2 = (this.pictureBox1.Height / 2);
                g.DrawLine(pen, 0, 0 + alow2, alow + this.pictureBox1.Width, alow2);//x
                g.DrawLine(pen, alow, 0, alow, this.pictureBox1.Height);//y
                g.DrawLine(pen, 0, 0 + alow2, alow + this.pictureBox1.Width, alow2);//x
                g.DrawLine(pen, 0, 0, 0, this.pictureBox1.Height);//top
                g.DrawLine(pen, 0, 0, this.pictureBox1.Width, 0);//left
                g.DrawLine(pen, 0, this.pictureBox1.Height - 1, this.pictureBox1.Width - 1, this.pictureBox1.Height - 1);//buttom
                g.DrawLine(pen, this.pictureBox1.Width - 1, 0, this.pictureBox1.Width - 1, this.pictureBox1.Height - 1);//right

            }
        }
        static double CalculateCovariance(double[] x, double[] y)
        {
            if (x.Length != y.Length)
                throw new ArgumentException("Массивы должны иметь одинаковую длину.");

            int n = x.Length;
            double sumX = x.Sum();
            double sumY = y.Sum();
            double sumXY = 0.0;

            for (int i = 0; i < n; i++)
            {
                sumXY += (x[i] - sumX / n) * (y[i] - sumY / n);
            }

            return sumXY / n;
        }
        private void Drawbalance()
        {
            {
                
                FormMain rx = new FormMain();
                this.textBox1.Text = rx.label_brY.Text;
                Random random = new Random();
                int min = 1;
                int max = 100;
                int randomNumber = random.Next(min, max);
                //  int s = Convert.ToInt32(PubliucX.coordinateX);
               // try
                
                    int X = Convert.ToInt32((PubliucX.coordinateX));
                    int Y = Convert.ToInt32(PubliucX.coordinateY);
               
               // var Y = random.Next(min, max);
             //  var X = random.Next(min, max);
                // summa = Convert.ToDouble(textBox2.Text);
                double a = 0.5;
                label1.Text = rx.changes;
             //   var x11 = rx.label_brX.Text;
                //int X = Convert.ToInt32(33);
                // int Y =Convert.ToInt32(2);
                using (Graphics g = this.pictureBox1.CreateGraphics())
                {    
                    Pen pen = new Pen(Color.Red); // Черная линия
                                                    // Рисуем линию от точки (0, 0) до ширины PictureBox
                    int alow = (this.pictureBox1.Width / 2);
                    int alow2 = (this.pictureBox1.Height / 2);
                    g.TranslateTransform(alow, alow2);
                    // g.RotateTransform(Convert.ToInt32(-180f));
                    if (PubliucX.coordinateX0 != 0)
                    {
                        g.DrawLine(pen, PubliucX.coordinateX0, PubliucX.coordinateY0, X, Y);//x
                    }
                }
                PubliucX.DataX[PubliucX.idexForMassive]= Convert.ToInt32(PubliucX.coordinateX);
                PubliucX.DataY[PubliucX.idexForMassive] = Convert.ToInt32(PubliucX.coordinateY);
                PubliucX.idexForMassive++;
                PubliucX.coordinateX0 = X;
                PubliucX.coordinateY0 = Y;
                
               // catch { }
            } 
           
        }
        private void DrawbalanceClosed()
        {
            {

                FormMain rx = new FormMain();
                this.textBox1.Text = rx.label_brY.Text;
                Random random = new Random();
              
                int X = Convert.ToInt32(PubliucX.coordinateXClosed);
                int Y = Convert.ToInt32(PubliucX.coordinateYClosed);
                // var Y = random.Next(min, max);
                //var X = random.Next(min, max);
                // summa = Convert.ToDouble(textBox2.Text);

                label1.Text = rx.changes;
                var x11 = rx.label_brX.Text;
                //int X = Convert.ToInt32(33);
                // int Y =Convert.ToInt32(2);
                using (Graphics g = this.pictureBox2.CreateGraphics())
                {
                    Pen pen = new Pen(Color.Red); // Черная линия
                                                  // Рисуем линию от точки (0, 0) до ширины PictureBox
                    int alow = (this.pictureBox2.Width / 2);
                    int alow2 = (this.pictureBox2.Height / 2);
                    g.TranslateTransform(alow, alow2);
                  //  g.RotateTransform(Convert.ToInt32(-180f));
                    if (PubliucX.coordinateY0Closed != 0)
                    {
                        g.DrawLine(pen, PubliucX.coordinateX0Closed, PubliucX.coordinateY0Closed, X, Y);//x
                    }
                }
                PubliucX.DataXClosed[PubliucX.idexForMassive] = Convert.ToInt32(PubliucX.coordinateXClosed);
                PubliucX.DataYClosed[PubliucX.idexForMassive] = Convert.ToInt32(PubliucX.coordinateYClosed);
                PubliucX.idexForMassive++;
                PubliucX.coordinateX0Closed = Convert.ToInt32(PubliucX.coordinateXClosed);
                PubliucX.coordinateY0Closed = Convert.ToInt32(PubliucX.coordinateYClosed);
            }

        }
        public double CalculateMatrixCovariance()
        {
            // Предположим, у нас есть два массива чисел
            double[] x = PubliucX.DataX;
            double[] y = PubliucX.DataY;
         

            // Вычисляем ковариацию
            double covariance = Statistics.Covariance(x,y);
            // Вычисляем ковариацию
            //double covariance = CalculateCovariance(x, y);

         
            return covariance;
        }

        private double CalculateDispersion(double[] a)
        {
            int N= PubliucX.DataX.Length;
          
            double MX()
            {
                double sum = 0;
                for (int i = 0; i < N; i++)
                {
                    sum += a[i];
                }
                return sum / N;
            }
            double DX()
            {
                double sum = 0;
                for (int i = 0; i < N; i++)
                {
                    sum += Math.Pow(a[i] - MX(), 2);
                }
                sum = sum / (N * (N - 1));
                return Math.Sqrt(sum);
            }
            double M_X = MX();
            double D_X = DX();
          
            return D_X;
        }
        private double CalculateDispersionClosed(double[] a)
        {
            int N = PubliucX.DataXClosed.Length;

            double MX()
            {
                double sum = 0;
                for (int i = 0; i < N; i++)
                {
                    sum += a[i];
                }
                return sum / N;
            }
            double DX()
            {
                double sum = 0;
                for (int i = 0; i < N; i++)
                {
                    sum += Math.Pow(a[i] - MX(), 2);
                }
                sum = sum / (N * (N - 1));
                return Math.Sqrt(sum);
            }
            double M_X = MX();
            double D_X = DX();

            return D_X;
        }
        public void calculateAxis()
        {

           
            double meanX = 0;
            double meanY = 0;
            double sdtX = 0;
            double sdtY = 0;
            double ks = Math.Sqrt(-2 * Math.Log(1 - 0.8 ));
            double[] a = new double[PubliucX.DataX.Length];

            PubliucX.DataX= PubliucX.DataX.Where(x => x != 0).ToArray();

            PubliucX.DataY = PubliucX.DataY.Where(x => x != 0).ToArray();
            double coeffAlfa = 0.5*Math.Atan(2 * CalculateMatrixCovariance() / (CalculateDispersion(PubliucX.DataX) - CalculateDispersion(PubliucX.DataY)));
            //for (int i = 0; i < a.Length; i++)
            //{   if (PubliucX.DataX[i] > 0)
            //    {
            //        a[i] = Math.Sqrt((Math.Pow(PubliucX.DataX[i] * Math.Cos(coeffAlfa) - PubliucX.DataY[i] * Math.Sin(coeffAlfa), 2)
            //            - (Math.Pow(ks * (PubliucX.DataX[i] * Math.Sin(coeffAlfa) + PubliucX.DataY[i] * Math.Cos(coeffAlfa)), 2))));
            //    }
            //    //if (a[i] < amin) { amin = a[i]; }

            //}
            float Ycov = Convert.ToInt32(CalculateMatrixCovariance() / CalculateDispersion(PubliucX.DataX)*100);

            coeffAlfa = coeffAlfa* 4;
            this.textBox2.Text = (coeffAlfa ).ToString();
           
     //       this.textBox2.Text = (ks).ToString();
            int size=0;
            for (int i = 0; i < PubliucX.DataX.Length; i++)
            {
                if (PubliucX.DataX[i] > 0) { size++; }
                meanX = meanX + PubliucX.DataX[i];
                meanY = meanY + PubliucX.DataY[i];

            }
             meanX = meanX / size;
            meanY = meanY / size;
           // переход в новую систему координат
            //for (int i = 0; i < PubliucX.DataX.Length; i++)
            //{
            //    PubliucX.DataX[i] = PubliucX.DataX[i] + meanX;
            //    PubliucX.DataY[i] = PubliucX.DataY[i] + meanY;
            //}

            double meantY = meanY;
            double meantX = meanX;
            // meanX = 0;
            for (int i = 0; i < PubliucX.DataX.Length; i++)
            {
                if (PubliucX.DataX[i] > 0)
                {
                  //  size++;
                    sdtX = sdtX + (Math.Pow(PubliucX.DataX[i] - meantX, 2));
                    sdtY = sdtY + (Math.Pow(PubliucX.DataY[i] - meantY, 2));
                }

            }
            sdtX = Math.Sqrt(sdtX / size);
            sdtY = Math.Sqrt(sdtY / size);
            //  PubliucX.DataY.
            //meanY = PubliucX.DataY.Mean();
            //meanX = PubliucX.DataX.Average();
            label1.Text = meanY.ToString();
            LabelmeanX.Text = meanX.ToString();
            LabelmeanY.Text = meanY.ToString();
            this.textBox1.Text = meanX.ToString();
           PubliucX.CenterOpen[0] = Convert.ToInt32(meanX).ToString();
            PubliucX.CenterOpen[1] = Convert.ToInt32(meanY).ToString();
            //
          
             //double elipsX = Statistics.StandardDeviation(PubliucX.DataX);
            //double elipsY = Statistics.StandardDeviation(PubliucX.DataY);
           double elipsX = sdtX;
           double elipsY = sdtY;
            elipseX.Text = elipsX.ToString();
            elipseY.Text=elipsY.ToString();
            PubliucX.SOpen = elipsX * ks * elipsY * ks;
            double leght=0;
            for (int i = 1; i < PubliucX.DataX.Length; i++)
            {
                leght =leght+Math.Sqrt(Math.Pow(PubliucX.DataX[i-1]-PubliucX.DataX[i],2)+ Math.Pow(PubliucX.DataY[i - 1] - PubliucX.DataY[i], 2));
          
            }
            PubliucX.LeghtOpen = leght;

            using (Graphics g = this.pictureBox1.CreateGraphics())
            {
                Pen pen = new Pen(Color.Black); // Черная линия
                Pen penYl = new Pen(Color.Yellow);                                // Рисуем линию от точки (0, 0) до ширины PictureBox
                int alow = (this.pictureBox1.Width / 2);
                int alow2 = (this.pictureBox1.Height / 2);
                g.TranslateTransform(alow, alow2);
               // g.RotateTransform(Convert.ToInt32(-180f));
                g.TranslateTransform(Convert.ToInt32(meanX), Convert.ToInt32(meanY));
                g.RotateTransform(Convert.ToInt32(coeffAlfa));
                g.DrawLine(pen, -100, 0, 100, 0);//x
                g.DrawLine(pen, 0, -100, 0, 100);//x
               // g.DrawLine(penYl, 0, 0, 100, Ycov);//x
                                                // Then to rotate, prepending rotation matrix.

                g.DrawEllipse(pen, -Convert.ToInt32(elipsX * ks), -Convert.ToInt32(elipsY*ks),  2*Convert.ToInt32(elipsX*ks), 2*Convert.ToInt32(elipsY*ks));//x
              
            }
        }
        public void calculateAxisClosed()
        {


            double meanX = 0;
            double meanY = 0;
           // double ks = Math.Sqrt(-2 * Math.Log(1 - 0.9));
            double ks = Math.Sqrt(-2 * Math.Log(1 - 0.8));
            double[] a = new double[PubliucX.DataXClosed.Length];


            double elipsX = Statistics.StandardDeviation(PubliucX.DataXClosed);
            double elipsY = Statistics.StandardDeviation(PubliucX.DataYClosed);

            double coeffAlfa = 0.5 * Math.Atan(2 * CalculateMatrixCovariance() / (CalculateDispersion(PubliucX.DataXClosed) - CalculateDispersion(PubliucX.DataYClosed)));
            coeffAlfa = coeffAlfa * 4;
            for (int i = 0; i < a.Length; i++)
            {
                a[i] = Math.Sqrt((Math.Pow(PubliucX.DataXClosed[i] * Math.Cos(coeffAlfa) - PubliucX.DataYClosed[i] * Math.Sin(coeffAlfa), 2)
                    - (Math.Pow(ks * (PubliucX.DataXClosed[i] * Math.Sin(coeffAlfa) + PubliucX.DataYClosed[i] * Math.Cos(coeffAlfa)), 2))));

                //if (a[i] < amin) { amin = a[i]; }

            }


            this.textBox2.Text = (coeffAlfa / 3, 14 * 180).ToString();

            this.textBox2.Text = (ks).ToString();

            for (int i = 0; i < PubliucX.DataXClosed.Length; i++)
            {

                meanX = meanX + PubliucX.DataXClosed[i];
                meanY = meanY + PubliucX.DataYClosed[i];

            }
            meanX = meanX / PubliucX.DataXClosed.Length;
            meanY = meanY / PubliucX.DataYClosed.Length;
            label1.Text = meanY.ToString();
            this.textBox1.Text = meanX.ToString();
            //  PubliucX.CenterOpen[0] = [];
            PubliucX.LeghtClosed = 700;
            PubliucX.SClosed = elipsX * ks * elipsY * ks;

            using (Graphics g = this.pictureBox2.CreateGraphics())
            {
                Pen pen = new Pen(Color.Black); // Черная линия
                Pen penYl = new Pen(Color.Yellow);                                // Рисуем линию от точки (0, 0) до ширины PictureBox
                int alow = (this.pictureBox1.Width / 2);
                int alow2 = (this.pictureBox1.Height / 2);
                g.TranslateTransform(alow, alow2);
                // g.RotateTransform(Convert.ToInt32(-180f));
                g.TranslateTransform(Convert.ToInt32(meanX), Convert.ToInt32(meanY));
                g.RotateTransform(Convert.ToInt32(coeffAlfa));
                g.DrawLine(pen, -100, 0, 100, 0);//x
                g.DrawLine(pen, 0, -100, 0, 100);//x
                                                 // g.DrawLine(penYl, 0, 0, 100, Ycov);//x
                                                 // Then to rotate, prepending rotation matrix.

                g.DrawEllipse(pen, -Convert.ToInt32(elipsX * ks), -Convert.ToInt32(elipsY * ks), 2 * Convert.ToInt32(elipsX * ks), 2 * Convert.ToInt32(elipsY * ks));//x

            }


            //double meanX = 0;
            //double meanY = 0;
            //double sdtX = 0;
            //double sdtY = 0;
            //double ks = Math.Sqrt(-2 * Math.Log(1 - 0.8));
            //double[] a = new double[PubliucX.DataXClosed.Length];

            //PubliucX.DataXClosed = PubliucX.DataXClosed.Where(x => x != 0).ToArray();

            //PubliucX.DataYClosed = PubliucX.DataYClosed.Where(x => x != 0).ToArray();
            //double coeffAlfa = 0.5 * Math.Atan(2 * CalculateMatrixCovariance() / (CalculateDispersionClosed(PubliucX.DataXClosed) - CalculateDispersionClosed(PubliucX.DataYClosed)));
            ////for (int i = 0; i < a.Length; i++)
            ////{   if (PubliucX.DataX[i] > 0)
            ////    {
            ////        a[i] = Math.Sqrt((Math.Pow(PubliucX.DataX[i] * Math.Cos(coeffAlfa) - PubliucX.DataY[i] * Math.Sin(coeffAlfa), 2)
            ////            - (Math.Pow(ks * (PubliucX.DataX[i] * Math.Sin(coeffAlfa) + PubliucX.DataY[i] * Math.Cos(coeffAlfa)), 2))));
            ////    }
            ////    //if (a[i] < amin) { amin = a[i]; }

            ////}
            //float Ycov = Convert.ToInt32(CalculateMatrixCovariance() / CalculateDispersionClosed(PubliucX.DataXClosed) * 100);

            //coeffAlfa = coeffAlfa * 4;
            //this.textBox2.Text = (coeffAlfa).ToString();

            ////       this.textBox2.Text = (ks).ToString();
            //int size = 0;
            //for (int i = 0; i < PubliucX.DataXClosed.Length; i++)
            //{
            //    if (PubliucX.DataX[i] > 0) { size++; }
            //    meanX = meanX + PubliucX.DataXClosed[i];
            //    meanY = meanY + PubliucX.DataYClosed[i];

            //}
            //meanX = meanX / size;
            //meanY = meanY / size;
            //// переход в новую систему координат
            ////for (int i = 0; i < PubliucX.DataX.Length; i++)
            ////{
            ////    PubliucX.DataX[i] = PubliucX.DataX[i] + meanX;
            ////    PubliucX.DataY[i] = PubliucX.DataY[i] + meanY;
            ////}

            //double meantY = meanY;
            //double meantX = meanX;
            //// meanX = 0;
            //for (int i = 0; i < PubliucX.DataXClosed.Length; i++)
            //{
            //    if (PubliucX.DataX[i] > 0)
            //    {
            //        //  size++;
            //        sdtX = sdtX + (Math.Pow(PubliucX.DataXClosed[i] - meantX, 2));
            //        sdtY = sdtY + (Math.Pow(PubliucX.DataYClosed[i] - meantY, 2));
            //    }

            //}
            //sdtX = Math.Sqrt(sdtX / size);
            //sdtY = Math.Sqrt(sdtY / size);
            ////  PubliucX.DataY.
            ////meanY = PubliucX.DataY.Mean();
            ////meanX = PubliucX.DataX.Average();
            //label1.Text = meanY.ToString();
            //LabelmeanX.Text = meanX.ToString();
            //LabelmeanY.Text = meanY.ToString();
            //this.textBox1.Text = meanX.ToString();
            ////PubliucX.Center[0] = Convert.ToInt32(meanX).ToString();
            ////PubliucX.CenterOpen[1] = Convert.ToInt32(meanY).ToString();
            ////

            ////double elipsX = Statistics.StandardDeviation(PubliucX.DataX);
            ////double elipsY = Statistics.StandardDeviation(PubliucX.DataY);
            //double elipsX = sdtX;
            //double elipsY = sdtY;
            //elipseX.Text = elipsX.ToString();
            //elipseY.Text = elipsY.ToString();
            //PubliucX.SOpen = elipsX * ks * elipsY * ks;
            //double leght = 0;
            //for (int i = 1; i < PubliucX.DataXClosed.Length; i++)
            //{
            //    leght = leght + Math.Sqrt(Math.Pow(PubliucX.DataXClosed[i - 1] - PubliucX.DataXClosed[i], 2) + Math.Pow(PubliucX.DataYClosed[i - 1] - PubliucX.DataYClosed[i], 2));

            //}
            //PubliucX.LeghtOpen = leght;

            //using (Graphics g = this.pictureBox2.CreateGraphics())
            //{
            //    Pen pen = new Pen(Color.Black); // Черная линия
            //    Pen penYl = new Pen(Color.Yellow);// Рисуем линию от точки (0, 0) до ширины PictureBox
            //    int alow = (this.pictureBox2.Width / 2);
            //    int alow2 = (this.pictureBox2.Height / 2);
            //    g.TranslateTransform(alow, alow2);
            //    // g.RotateTransform(Convert.ToInt32(-180f));
            //    g.TranslateTransform(Convert.ToInt32(meanX), Convert.ToInt32(meanY));
            //    g.RotateTransform(Convert.ToInt32(coeffAlfa));
            //    g.DrawLine(pen, -100, 0, 100, 0);//x
            //    g.DrawLine(pen, 0, -100, 0, 100);//x
            //                                     // g.DrawLine(penYl, 0, 0, 100, Ycov);//x
            //                                     // Then to rotate, prepending rotation matrix.

            //    g.DrawEllipse(pen, -Convert.ToInt32(elipsX * ks), -Convert.ToInt32(elipsY * ks), 2 * Convert.ToInt32(elipsX * ks), 2 * Convert.ToInt32(elipsY * ks));//x

            //}
        }
        public void plotAxis()
        {
          
        }
        private void BOS_Load(object sender, EventArgs e)
        {
            
        }
       
        private void pictureBox1_MouseDown(object sender, MouseEventArgs e)
        {
           
            // double[] ys3f = Filtrate3;
            // create a series for each line
            // Series series1 = new Series("Первый канал");
            //  series1.Points.DataBindY(pointsArray);
            // series1.ChartType = SeriesChartType.FastLine;
            // Set palette.
           
        }
        int ai = 0;
        private void button1_Click(object sender, EventArgs e)
        {
            
           timer1.Enabled = true;
           timer2.Enabled=true;
            CreateXY();
         //   CalculateDispersion();

        }

        float X0 = 0;
        float Y0 = 0;
        float maxX = 0;
        float maxY = 0;
        float minX = 0;
        float minY = 0; 
        
        private void timer1_Tick(object sender, EventArgs e)
        {
            
       
            //   var min0 = Random(1,2) ;
            // var min15 = 1;
            Drawbalance();
            

            // double[] ys3f = Filtrate3;
            // create a series for each line
            // Series series1 = new Series("Первый канал");
            //  series1.Points.DataBindY(pointsArray);
            // series1.ChartType = SeriesChartType.FastLine;
            // Set palette.
         
          
            CalculateMatrixCovariance();
            
        }
        
        private void timer2_Tick(object sender, EventArgs e)
        {
            //FormMain rx = new FormMain();
            //this.textBox1.Text = rx.label_brDF.Text;
            //float asd = float.Parse(rx.textBox1.Text);
            //string numberString = "3,14";
            //float number = Convert.ToSingle(numberString);
            //this.textBox1.Text = asd.ToString(); переход между формами

            timer1.Enabled = false;
            timer2.Enabled = false;
            calculateAxis();
            CentrOpen.Text = PubliucX.CenterOpen[0]+"  " + PubliucX.CenterOpen[1];
            LeghtOpen.Text = PubliucX.LeghtOpen.ToString();
            SOpen.Text = PubliucX.SOpen.ToString();
            double[] xii = PubliucX.DataX;
            double[] yii = PubliucX.DataY;
            xii=xii.Where(x => x != 0).ToArray();
            yii = yii.Where(x => x != 0).ToArray();
        }

        private void textBox1_TextChanged(object sender, EventArgs e)
        {
           
        }

        private void CreateXY(object sender, EventArgs e)
        {

        }

        private void pictureBox1_LoadCompleted(object sender, AsyncCompletedEventArgs e)
        {
            CreateXY();
        }

        private void tableLayoutPanel1_Paint(object sender, PaintEventArgs e)
        {

        }

        private void button2_Click(object sender, EventArgs e)
        {

            timer3.Enabled = true;
            timer4.Enabled = true;
            CreateXYClosed();
            presenter.bClosed_clicked();
        }

        private void timer4_Tick(object sender, EventArgs e)
        {
            timer3.Enabled = false;
            timer4.Enabled = false;
            calculateAxisClosed();
            CentrClosed.Text = PubliucX.CenterClosed.ToString();
            LeghtClosed.Text = PubliucX.LeghtClosed.ToString();
            SClosed.Text = PubliucX.SClosed.ToString();
        }

        private void timer3_Tick(object sender, EventArgs e)
        {
            DrawbalanceClosed();


        }

        private void button3_Click(object sender, EventArgs e)
        {

        }

        private void pictureBox1_Click(object sender, EventArgs e)
        {
            Elipse_test(PubliucX.DataX, PubliucX.DataY);
        }
        // Элипс 

        void Elipse_test(double[] x, double[] y)
        {
            double centerX = x.Average();
            double centerY = y.Average();

            double covXX = x.Zip(x, (xi, xj) => (xi - centerX) * (xj - centerX)).Sum() / x.Length;
            double covYY = y.Zip(y, (yi, yj) => (yi - centerY) * (yj - centerY)).Sum() / y.Length;
            double covXY = x.Zip(y, (xi, yi) => (xi - centerX) * (yi - centerY)).Sum() / x.Length;

            double trace = covXX + covYY;
            double determinant = covXX * covYY - covXY * covXY;
            double discriminant = Math.Sqrt(trace * trace / 4 - determinant);

            double lambda1 = trace / 2 + discriminant;
            double lambda2 = trace / 2 - discriminant;

            double width = 2 * Math.Sqrt(lambda1) * 2; // Масштабирование
            double height = 2 * Math.Sqrt(lambda2) * 2;
            double angle = 0.5 * Math.Atan2(2 * covXY, covXX - covYY);

            // Масштабирование данных для отображения
            double scaleX = pictureBox2.Width / (x.Max() - x.Min());
            double scaleY = pictureBox2.Height / (y.Max() - y.Min());
            double scale = Math.Min(scaleX, scaleY);

            // Рисование точек
            Graphics g = pictureBox2.CreateGraphics();
            g.SmoothingMode = System.Drawing.Drawing2D.SmoothingMode.AntiAlias;

            for (int i = 0; i < x.Length; i++)
            {
                float px = (float)((x[i] - x.Min()) * scale);
                float py = (float)((y[i] - y.Min()) * scale);
                g.FillEllipse(Brushes.Blue, px - 2, py - 2, 4, 4);
            }

            // Рисование эллипса
            float ellipseX = (float)((centerX - x.Min()) * scale);
            float ellipseY = (float)((centerY - y.Min()) * scale);
            float ellipseWidth = (float)(width * scale);
            float ellipseHeight = (float)(height * scale);

            g.TranslateTransform(ellipseX, ellipseY);
            g.RotateTransform((float)(angle * 180 / Math.PI));
            g.DrawEllipse(new Pen(Color.Red, 2), -ellipseWidth / 2, -ellipseHeight / 2, ellipseWidth, ellipseHeight);

            // Рисование осей эллипса
            DrawAxes(g, ellipseWidth, ellipseHeight);

            g.ResetTransform();
        }
        private void DrawAxes(Graphics g, float ellipseWidth, float ellipseHeight)
        {
            // Рисование большой оси (главной оси)
            g.DrawLine(new Pen(Color.Green, 2), -ellipseWidth / 2, 0, ellipseWidth / 2, 0);

            // Рисование малой оси (второстепенной оси)
            g.DrawLine(new Pen(Color.Green, 2), 0, -ellipseHeight / 2, 0, ellipseHeight / 2);
        }
        private void pictureBox2_Click(object sender, EventArgs e)
        {
            Elipse_test(PubliucX.DataXClosed, PubliucX.DataYClosed);
        }

        private void SClosed_TextChanged(object sender, EventArgs e)
        {

        }

        private void button4_Click(object sender, EventArgs e)
        {
            this.Close();
        }

        private void button5_Click(object sender, EventArgs e)
        {
            presenter.button5_clicked();
          
            
         
        }

        private void pictureBox3_Click(object sender, EventArgs e)
        {
            
            pictureBox1.Image = pictureBox2.Image;
            pictureBox1.SizeMode = PictureBoxSizeMode.Zoom;
        }

        private void button6_Click(object sender, EventArgs e)
        {
            presenter.bClosed_clicked();
           // presenter.button_clicked();
        }
    }
}

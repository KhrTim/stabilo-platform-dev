using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;

namespace WiiBalanceWalker
{
    public static class PubliucX
    {   //public for open eyes
        public static string coordinateX = "0";
        public static string coordinateY = "0";
        public static int coordinateX0 = 0;
        public static int coordinateY0 = 0;
        public static int idexForMassive = 0;
        public static double[] DataX = new double[100];
        public static double[] DataY = new double[100];
        public static string [] CenterOpen = new string [2];
        public static double LeghtOpen = 0;
        public static double SOpen = 0;
        // public for closed eyes
        public static string coordinateXClosed = "0";
        public static string coordinateYClosed = "0";
        public static int coordinateX0Closed = 0;
        public static int coordinateY0Closed = 0;
        public static int idexForMassiveClosed = 0;
        public static double[] DataXClosed = new double[100];
        public static double[] DataYClosed = new double[100];
        public static double[] CenterClosed = new double[2];
        public static double LeghtClosed = 0;
        public static double SClosed = 0;
        //for bos
        public static string coordinateXeverlasting= "0";
        public static string coordinateYeverlasting = "0";
        public static int coordinateX0everlasting = 0;
        public static int coordinateY0everlasting = 0;
        public static int idexForMassiveeverlasting = 0;
        public static double[] DataXeverlasting = new double[100000000];
        public static double[] DataYeverlasting = new double[100000000];

    }
}

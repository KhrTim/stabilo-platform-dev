using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Linq;
using System.Runtime.CompilerServices;
using System.Text;
using System.Threading.Tasks;

interface ViewOutputIntface
{
    void button5_clicked();
    void bClosed_clicked();
    void button_clicked();
    // методы которые должны быть в презентере
}

namespace WiiBalanceWalker
{
    class BOS_Presenter : ViewOutputIntface
    {

        public void button5_clicked()
        {
            string pythonPath = "C:\\My project (3)\\.ven\\Scripts\\python"; // или "python3" на Linux/Mac

            // Путь к Python скрипту
            string scriptPath = "C:\\Users\\Admin\\Desktop\\Vscode.py";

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

            }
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
        public void bClosed_clicked()
        {
            string pythonPath = "C:\\My project (3)\\.ven\\Scripts\\python"; // или "python3"

            // Путь к Python скрипту
            string scriptPath = "C:\\Users\\Admin\\VRConcept\\open.py";

            // Аргументы для Python скрипта 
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

            }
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

        public void button_clicked()
        {
            string pythonPath = "C:\\My project (3)\\.ven\\Scripts\\python"; // или "python3" на Linux/Mac

            // Путь к Python скрипту
            string scriptPath = "C:\\Users\\Admin\\Desktop\\Close.py";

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

            }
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
    }

}


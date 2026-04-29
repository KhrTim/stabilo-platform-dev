#include "core/pipeline.hpp"
#include "capture/video_stub.hpp"
#include "detectors/yolo_detector.hpp"
#include "publishers/visualizer.hpp"
#include "publishers/zmq_publisher.hpp"

#include <opencv2/highgui.hpp>
#include <iostream>
#include <string>
#include <vector>

void printUsage(const char* prog) {
    std::cout << "Usage: " << prog << " [options]\n\n"
              << "Capture Source:\n"
              << "  --cameras <id1> <id2> [...]  Use real USB cameras (default mode)\n"
              << "  --stub                       Use video files instead of cameras\n\n"
              << "Stub Options (requires --stub):\n"
              << "  --subject <id>               MPI subject ID (1-8, default: 1)\n"
              << "  --sequence <id>              MPI sequence ID (1-2, default: 1)\n"
              << "  --views <v1> <v2> [...]      Camera view IDs (0-13, default: 5 8)\n"
              << "  --dataset-dir <path>         Dataset root (default: test/datasets/mpi_inf_3dhp)\n\n"
              << "Common Options:\n"
              << "  --model <path>               ONNX model (default: yolov8n-pose.onnx)\n"
              << "  --calibration <path>         JSON calibration (default: calibration.json)\n"
              << "  --width <px>                 Frame width (default: 640)\n"
              << "  --height <px>                Frame height (default: 480)\n"
              << "  --z-offset <mm>              Z-axis offset\n"
              << "  --z-min <mm>                 Min Z for visualization\n"
              << "  --z-max <mm>                 Max Z for visualization\n"
              << "  --zmq-port <port>            ZMQ publish port (default: 5555)\n"
              << "  --headless                   Disable visualization\n"
              << "  --help                       Show this help\n\n"
              << "Examples:\n"
              << "  " << prog << " --cameras 0 2\n"
              << "  " << prog << " --stub --subject 1 --sequence 1 --views 5 8\n";
}

int main(int argc, char* argv[]) {
    // Mode selection
    bool use_stub = false;

    // Camera options
    std::vector<int> camera_ids;

    // Stub options
    int subject = 1;
    int sequence = 1;
    std::vector<int> views = {5, 8};
    std::string dataset_dir = "test/datasets/mpi_inf_3dhp";

    // Common options
    std::string model_path = "yolov8n-pose.onnx";
    std::string calibration_path = "calibration.json";
    int width = 640;
    int height = 480;
    float z_offset = 0.0f;
    float z_min = -1000.0f;
    float z_max = 2000.0f;
    int zmq_port = 5555;
    bool headless = false;

    // Parse arguments
    for (int i = 1; i < argc; ++i) {
        std::string arg = argv[i];

        if (arg == "--help") {
            printUsage(argv[0]);
            return 0;
        } else if (arg == "--stub") {
            use_stub = true;
        } else if (arg == "--cameras") {
            while (i + 1 < argc && argv[i + 1][0] != '-') {
                camera_ids.push_back(std::stoi(argv[++i]));
            }
        } else if (arg == "--subject" && i + 1 < argc) {
            subject = std::stoi(argv[++i]);
        } else if (arg == "--sequence" && i + 1 < argc) {
            sequence = std::stoi(argv[++i]);
        } else if (arg == "--views") {
            views.clear();
            while (i + 1 < argc && argv[i + 1][0] != '-') {
                views.push_back(std::stoi(argv[++i]));
            }
        } else if (arg == "--dataset-dir" && i + 1 < argc) {
            dataset_dir = argv[++i];
        } else if (arg == "--model" && i + 1 < argc) {
            model_path = argv[++i];
        } else if (arg == "--calibration" && i + 1 < argc) {
            calibration_path = argv[++i];
        } else if (arg == "--width" && i + 1 < argc) {
            width = std::stoi(argv[++i]);
        } else if (arg == "--height" && i + 1 < argc) {
            height = std::stoi(argv[++i]);
        } else if (arg == "--z-offset" && i + 1 < argc) {
            z_offset = std::stof(argv[++i]);
        } else if (arg == "--z-min" && i + 1 < argc) {
            z_min = std::stof(argv[++i]);
        } else if (arg == "--z-max" && i + 1 < argc) {
            z_max = std::stof(argv[++i]);
        } else if (arg == "--zmq-port" && i + 1 < argc) {
            zmq_port = std::stoi(argv[++i]);
        } else if (arg == "--headless") {
            headless = true;
        }
    }

    // Validate arguments
    if (use_stub) {
        if (views.size() < 2) {
            std::cerr << "Error: --stub requires at least 2 views\n";
            printUsage(argv[0]);
            return 1;
        }
    } else {
        if (camera_ids.empty()) {
            std::cerr << "Error: --cameras required (or use --stub)\n";
            printUsage(argv[0]);
            return 1;
        }
        if (camera_ids.size() < 2) {
            std::cerr << "Error: At least 2 cameras required\n";
            return 1;
        }
    }

    // Setup pipeline
    pose3d::Pipeline pipeline;

    try {
        // Setup detector
        pipeline.setDetector(std::make_unique<pose3d::YoloDetector>(model_path));

        // Setup ZMQ publisher
        std::string zmq_endpoint = "tcp://*:" + std::to_string(zmq_port);
        pipeline.addPublisher(std::make_unique<pose3d::ZmqPublisher>(zmq_endpoint));

        // Setup visualizer if not headless
        pose3d::Visualizer* visualizer = nullptr;
        if (!headless) {
            auto vis = std::make_unique<pose3d::Visualizer>(800, 600);
            visualizer = vis.get();
            pipeline.addPublisher(std::move(vis));
        }

        // Create capture source and get camera IDs
        if (use_stub) {
            std::cout << "Mode: Video Stub (MPI-INF-3DHP)\n";
            std::cout << "  Subject: " << subject << "\n";
            std::cout << "  Sequence: " << sequence << "\n";
            std::cout << "  Views: ";
            for (int v : views) std::cout << v << " ";
            std::cout << "\n\n";

            auto stub_opt = pose3d::createMPIStub(subject, sequence, views,
                                                 dataset_dir, width, height);
            if (!stub_opt) {
                std::cerr << "Failed to create video stub\n";
                return 1;
            }

            auto stub = std::make_unique<pose3d::VideoStub>(std::move(*stub_opt));
            camera_ids.clear();
            for (size_t i = 0; i < views.size(); ++i) {
                camera_ids.push_back(static_cast<int>(i));
            }
            pipeline.setCaptureSource(std::move(stub));
        } else {
            std::cout << "Mode: Real Cameras\n";
            std::cout << "  Camera IDs: ";
            for (int id : camera_ids) std::cout << id << " ";
            std::cout << "\n\n";
            // Pipeline will auto-create MultiCamera in initialize()
        }

        // Initialize pipeline
        if (!pipeline.initialize(camera_ids, calibration_path, width, height)) {
            std::cerr << "Failed to initialize pipeline\n";
            return 1;
        }

        std::cout << "Pipeline initialized. Starting capture...\n";
        std::cout << "  Model: " << model_path << "\n";
        std::cout << "  ZMQ: " << zmq_endpoint << "\n";
        std::cout << "  Headless: " << (headless ? "yes" : "no") << "\n";
        std::cout << "\nControls:\n";
        std::cout << "  q: Quit\n";
        std::cout << "  s: Save snapshot\n";
        std::cout << "  3: Toggle 3D view\n";
        std::cout << "  a/d: Rotate azimuth\n";
        std::cout << "  w/z: Rotate elevation\n";
        std::cout << "  r: Reset view\n\n";

        // Run pipeline with keyboard controls
        float azimuth = -60.0f;
        float elevation = 30.0f;

        pipeline.run([&](int key) {
            if (!headless && visualizer) {
                if (key == 'a') {
                    azimuth -= 10.0f;
                    visualizer->setViewAngles(azimuth, elevation);
                } else if (key == 'd') {
                    azimuth += 10.0f;
                    visualizer->setViewAngles(azimuth, elevation);
                } else if (key == 'w') {
                    elevation += 10.0f;
                    visualizer->setViewAngles(azimuth, elevation);
                } else if (key == 'z') {
                    elevation -= 10.0f;
                    visualizer->setViewAngles(azimuth, elevation);
                } else if (key == 'r') {
                    azimuth = -60.0f;
                    elevation = 30.0f;
                    visualizer->setViewAngles(azimuth, elevation);
                }

                cv::Mat img = visualizer->getLastImage();
                if (!img.empty()) {
                    std::string window_name = use_stub ? "3D Skeleton (Video Stub)" : "3D Skeleton";
                    cv::imshow(window_name, img);
                }
            }
            return true;
        });

        std::cout << "\nShutdown complete.\n";
        std::cout << "Processed " << pipeline.getFrameCount() << " frames\n";
        return 0;

    } catch (const std::exception& e) {
        std::cerr << "Error: " << e.what() << std::endl;
        return 1;
    }
}

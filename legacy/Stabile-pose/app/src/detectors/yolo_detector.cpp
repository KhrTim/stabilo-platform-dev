#include "detectors/yolo_detector.hpp"
#include <opencv2/imgproc.hpp>
#include <opencv2/dnn.hpp>
#include <algorithm>
#include <cmath>
#include <iostream>

namespace pose3d {

YoloDetector::YoloDetector(const std::string& model_path,
                           float conf_threshold,
                           float nms_threshold)
    : env_(ORT_LOGGING_LEVEL_WARNING, "YoloDetector"),
      session_(nullptr),
      conf_threshold_(conf_threshold),
      nms_threshold_(nms_threshold) {

    Ort::SessionOptions options;
    options.SetIntraOpNumThreads(0);
    options.SetGraphOptimizationLevel(GraphOptimizationLevel::ORT_ENABLE_ALL);

    // Try to use CUDA if available
    try {
        OrtCUDAProviderOptions cuda_options;
        cuda_options.device_id = 0;
        options.AppendExecutionProvider_CUDA(cuda_options);
        std::cout << "CUDA execution provider enabled" << std::endl;
    } catch (const Ort::Exception& e) {
        std::cout << "CUDA not available, using CPU: " << e.what() << std::endl;
    }

    // ORT 1.18+ on Windows requires wchar_t path
    std::wstring wpath(model_path.begin(), model_path.end());
    Ort::Session tmp_session(env_, wpath.c_str(), options);
    session_ = std::move(tmp_session);

    auto input_info = session_.GetInputTypeInfo(0);
    auto tensor_info = input_info.GetTensorTypeAndShapeInfo();
    input_shape_ = tensor_info.GetShape();

    if (input_shape_.size() == 4) {
        input_height_ = static_cast<int>(input_shape_[2]);
        input_width_ = static_cast<int>(input_shape_[3]);
    }

    input_names_.push_back("images");
    output_names_.push_back("output0");
}

cv::Mat YoloDetector::preprocess(const cv::Mat& image, LetterboxInfo& info) {
    float scale = std::min(static_cast<float>(input_width_) / image.cols,
                          static_cast<float>(input_height_) / image.rows);

    int new_width = static_cast<int>(image.cols * scale);
    int new_height = static_cast<int>(image.rows * scale);

    info.scale = scale;
    info.pad_x = (input_width_ - new_width) / 2;
    info.pad_y = (input_height_ - new_height) / 2;

    cv::Mat resized;
    cv::resize(image, resized, cv::Size(new_width, new_height));

    cv::Mat padded(input_height_, input_width_, CV_8UC3, cv::Scalar(114, 114, 114));
    resized.copyTo(padded(cv::Rect(info.pad_x, info.pad_y, new_width, new_height)));

    cv::Mat rgb;
    cv::cvtColor(padded, rgb, cv::COLOR_BGR2RGB);

    cv::Mat blob;
    rgb.convertTo(blob, CV_32F, 1.0 / 255.0);

    return blob;
}

std::vector<Skeleton2D> YoloDetector::postprocess(const float* output, int num_detections,
                                                   const LetterboxInfo& info,
                                                   const cv::Size& original_size) {
    std::vector<Skeleton2D> detections;
    std::vector<cv::Rect> boxes;
    std::vector<float> confidences;
    std::vector<std::array<Keypoint, NUM_KEYPOINTS>> keypoints_list;

    for (int i = 0; i < num_detections; ++i) {
        const float* det = output + i * 56;

        float cx = det[0];
        float cy = det[1];
        float w = det[2];
        float h = det[3];
        float conf = det[4];

        if (conf < conf_threshold_) continue;

        float x1 = (cx - w / 2 - info.pad_x) / info.scale;
        float y1 = (cy - h / 2 - info.pad_y) / info.scale;
        float x2 = (cx + w / 2 - info.pad_x) / info.scale;
        float y2 = (cy + h / 2 - info.pad_y) / info.scale;

        x1 = std::clamp(x1, 0.0f, static_cast<float>(original_size.width));
        y1 = std::clamp(y1, 0.0f, static_cast<float>(original_size.height));
        x2 = std::clamp(x2, 0.0f, static_cast<float>(original_size.width));
        y2 = std::clamp(y2, 0.0f, static_cast<float>(original_size.height));

        boxes.emplace_back(static_cast<int>(x1), static_cast<int>(y1),
                          static_cast<int>(x2 - x1), static_cast<int>(y2 - y1));
        confidences.push_back(conf);

        std::array<Keypoint, NUM_KEYPOINTS> kps;
        for (int k = 0; k < NUM_KEYPOINTS; ++k) {
            float kp_x = (det[5 + k * 3 + 0] - info.pad_x) / info.scale;
            float kp_y = (det[5 + k * 3 + 1] - info.pad_y) / info.scale;
            float kp_conf = det[5 + k * 3 + 2];

            kps[k].x = std::clamp(kp_x, 0.0f, static_cast<float>(original_size.width));
            kps[k].y = std::clamp(kp_y, 0.0f, static_cast<float>(original_size.height));
            kps[k].confidence = kp_conf;
        }
        keypoints_list.push_back(kps);
    }

    std::vector<int> indices;
    cv::dnn::NMSBoxes(boxes, confidences, conf_threshold_, nms_threshold_, indices);

    for (int idx : indices) {
        Skeleton2D skeleton;
        skeleton.bbox = boxes[idx];
        skeleton.confidence = confidences[idx];
        skeleton.keypoints = keypoints_list[idx];
        detections.push_back(skeleton);
    }

    return detections;
}

std::vector<Skeleton2D> YoloDetector::detect(const Frame& frame) {
    LetterboxInfo info;
    cv::Mat preprocessed = preprocess(frame.image, info);

    std::vector<float> input_data(input_height_ * input_width_ * 3);
    for (int c = 0; c < 3; ++c) {
        for (int h = 0; h < input_height_; ++h) {
            for (int w = 0; w < input_width_; ++w) {
                input_data[c * input_height_ * input_width_ + h * input_width_ + w] =
                    preprocessed.at<cv::Vec3f>(h, w)[c];
            }
        }
    }

    std::vector<int64_t> input_shape = {1, 3, input_height_, input_width_};
    auto memory_info = Ort::MemoryInfo::CreateCpu(OrtArenaAllocator, OrtMemTypeDefault);
    Ort::Value input_tensor = Ort::Value::CreateTensor<float>(
        memory_info, input_data.data(), input_data.size(),
        input_shape.data(), input_shape.size());

    auto outputs = session_.Run(Ort::RunOptions{nullptr},
                                input_names_.data(), &input_tensor, 1,
                                output_names_.data(), 1);

    auto output_info = outputs[0].GetTensorTypeAndShapeInfo();
    auto output_shape = output_info.GetShape();

    if (output_shape.size() < 3) {
        std::cerr << "Unexpected ONNX output shape: expected 3 dimensions, got "
                  << output_shape.size() << std::endl;
        return {};
    }

    const float* output_data = outputs[0].GetTensorData<float>();

    int num_detections = static_cast<int>(output_shape[2]);

    std::vector<float> transposed(56 * num_detections);
    for (int i = 0; i < 56; ++i) {
        for (int j = 0; j < num_detections; ++j) {
            transposed[j * 56 + i] = output_data[i * num_detections + j];
        }
    }

    return postprocess(transposed.data(), num_detections, info, frame.image.size());
}

}  // namespace pose3d

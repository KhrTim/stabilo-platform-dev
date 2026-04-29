#pragma once

#include "interfaces/i_detector.hpp"
#include <onnxruntime_cxx_api.h>
#include <string>

namespace pose3d {

class YoloDetector : public IDetector {
public:
    explicit YoloDetector(const std::string& model_path,
                          float conf_threshold = 0.5f,
                          float nms_threshold = 0.45f);
    ~YoloDetector() override = default;

    std::vector<Skeleton2D> detect(const Frame& frame) override;
    std::string name() const override { return "YoloDetector"; }

private:
    struct LetterboxInfo {
        float scale;
        int pad_x;
        int pad_y;
    };

    cv::Mat preprocess(const cv::Mat& image, LetterboxInfo& info);
    std::vector<Skeleton2D> postprocess(const float* output, int num_detections,
                                         const LetterboxInfo& info,
                                         const cv::Size& original_size);

    Ort::Env env_;
    Ort::Session session_;
    Ort::AllocatorWithDefaultOptions allocator_;

    std::vector<const char*> input_names_;
    std::vector<const char*> output_names_;
    std::vector<int64_t> input_shape_;

    float conf_threshold_;
    float nms_threshold_;
    int input_width_ = 640;
    int input_height_ = 640;
};

}  // namespace pose3d

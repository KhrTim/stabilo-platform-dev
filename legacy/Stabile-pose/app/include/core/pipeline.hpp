#pragma once

#include "calibration/calibration_data.hpp"
#include "core/reconstruction.hpp"
#include "core/types.hpp"
#include "interfaces/i_capture_source.hpp"
#include "interfaces/i_detector.hpp"
#include "interfaces/i_postprocessor.hpp"
#include "interfaces/i_preprocessor.hpp"
#include "interfaces/i_publisher.hpp"
#include <functional>
#include <memory>
#include <vector>

namespace pose3d {

class Pipeline {
public:
    Pipeline();
    ~Pipeline();

    void setDetector(DetectorPtr detector);
    void addPreProcessor(PreProcessorPtr processor);
    void addPostProcessor(PostProcessorPtr processor);
    void addPublisher(PublisherPtr publisher);

    // Set custom capture source (MultiCamera or VideoStub)
    void setCaptureSource(std::unique_ptr<ICaptureSource> capture_source);

    bool initialize(const std::vector<int>& camera_ids,
                    const std::string& calibration_path,
                    int width = 640, int height = 480);

    void run(std::function<bool(int key)> on_key = nullptr);
    void stop();

    int getFrameCount() const { return frame_count_; }

private:
    void processFrame();

    DetectorPtr detector_;
    std::vector<PreProcessorPtr> preprocessors_;
    std::vector<PostProcessorPtr> postprocessors_;
    std::vector<PublisherPtr> publishers_;

    std::unique_ptr<ICaptureSource> capture_source_;
    std::unique_ptr<CalibrationData> calibration_;
    std::unique_ptr<Reconstruction> reconstruction_;

    bool running_ = false;
    int frame_count_ = 0;
};

}  // namespace pose3d

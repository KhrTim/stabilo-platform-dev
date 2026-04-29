#pragma once

#include "interfaces/i_publisher.hpp"
#include <zmq.hpp>
#include <string>

namespace pose3d {

class ZmqPublisher : public IPublisher {
public:
    explicit ZmqPublisher(const std::string& endpoint = "tcp://*:5555");
    ~ZmqPublisher() override = default;

    void publish(const PublishData& data) override;
    std::string name() const override { return "ZmqPublisher"; }

private:
    std::string formatMessage(const PublishData& data);

    zmq::context_t context_;
    zmq::socket_t socket_;
};

}  // namespace pose3d

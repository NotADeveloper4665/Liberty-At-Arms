#include <swappy/swappyVk.h>
extern "C" VkResult liberty_smoke(JNIEnv* env, jobject activity, VkPhysicalDevice physical,
    VkDevice device, VkQueue queue, uint32_t family, VkSwapchainKHR swapchain,
    ANativeWindow* window, const VkPresentInfoKHR* info) {
    SwappyVk_setQueueFamilyIndex(device,queue,family);
    uint64_t ns=0;
    if (!SwappyVk_initAndGetRefreshCycleDuration(env,activity,physical,device,swapchain,&ns)) {
        return VK_ERROR_INITIALIZATION_FAILED;
    }
    SwappyVk_setWindow(device,swapchain,window);
    SwappyVk_setAutoSwapInterval(false);
    SwappyVk_setSwapIntervalNS(device,swapchain,SWAPPY_SWAP_30FPS);
    auto result=SwappyVk_queuePresent(queue,info);
    SwappyVk_destroySwapchain(device,swapchain);
    return result;
}

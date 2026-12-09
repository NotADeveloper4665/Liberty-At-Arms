#include <SDL3/SDL.h>
#include <SDL3/SDL_main.h>
#include <SDL3/SDL_vulkan.h>
#include <vulkan/vulkan.h>

int main(int, char**) {
    if (!SDL_Init(SDL_INIT_VIDEO)) {
        SDL_LogError(SDL_LOG_CATEGORY_APPLICATION, "%s", SDL_GetError());
        return 1;
    }
    SDL_Window* window = SDL_CreateWindow("Liberty Vulkan probe", 320, 240,
                                          SDL_WINDOW_VULKAN);
    if (!window) {
        SDL_LogError(SDL_LOG_CATEGORY_APPLICATION, "%s", SDL_GetError());
        SDL_Quit();
        return 1;
    }

    Uint32 count = 0;
    const auto* extensions = SDL_Vulkan_GetInstanceExtensions(&count);
    VkApplicationInfo app{};
    app.sType = VK_STRUCTURE_TYPE_APPLICATION_INFO;
    app.pApplicationName = "Liberty-At-Arms probe";
    app.apiVersion = VK_API_VERSION_1_0;
    VkInstanceCreateInfo create{};
    create.sType = VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO;
    create.pApplicationInfo = &app;
    create.enabledExtensionCount = count;
    create.ppEnabledExtensionNames = extensions;

    VkInstance instance = VK_NULL_HANDLE;
    VkSurfaceKHR surface = VK_NULL_HANDLE;
    int result = 1;
    if (!extensions) {
        SDL_LogError(SDL_LOG_CATEGORY_APPLICATION, "%s", SDL_GetError());
    } else if (const VkResult rc = vkCreateInstance(&create, nullptr, &instance);
               rc != VK_SUCCESS) {
        SDL_LogError(SDL_LOG_CATEGORY_APPLICATION, "vkCreateInstance: %d", int(rc));
    } else if (!SDL_Vulkan_CreateSurface(window, instance, nullptr, &surface)) {
        SDL_LogError(SDL_LOG_CATEGORY_APPLICATION, "%s", SDL_GetError());
    } else {
        SDL_Log("Vulkan instance and SDL surface created (no rendering tested)");
        result = 0;
    }
    if (surface) SDL_Vulkan_DestroySurface(instance, surface, nullptr);
    if (instance) vkDestroyInstance(instance, nullptr);
    SDL_DestroyWindow(window);
    SDL_Quit();
    return result;
}

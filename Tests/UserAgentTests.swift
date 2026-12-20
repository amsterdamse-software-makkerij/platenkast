import Foundation
import Testing
@testable import VinylArt

struct UserAgentTests {
    @Test func namesTheVersionAndTheSupportPage() {
        let userAgent = UserAgent.string(infoDictionary: ["CFBundleShortVersionString": "0.18.2"])
        #expect(userAgent == "VinylArt/0.18.2 ( https://amsterdamse-software-makkerij.github.io/vinylart/support.html )")
    }

    @Test func leavesOutAMissingVersion() {
        let expected = "VinylArt ( https://amsterdamse-software-makkerij.github.io/vinylart/support.html )"
        #expect(UserAgent.string(infoDictionary: [:]) == expected)
        #expect(UserAgent.string(infoDictionary: ["CFBundleShortVersionString": ""]) == expected)
        #expect(UserAgent.string(infoDictionary: nil) == expected)
    }

    @Test func appBundleSuppliesAVersion() {
        #expect(UserAgent.app.hasPrefix("VinylArt/"))
    }
}

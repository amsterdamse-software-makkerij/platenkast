import Foundation
import Testing
@testable import Platenkast

struct UserAgentTests {
    @Test func namesTheVersionAndTheSupportPage() {
        let userAgent = UserAgent.string(infoDictionary: ["CFBundleShortVersionString": "0.18.2"])
        #expect(userAgent == "Platenkast/0.18.2 ( https://amsterdamse-software-makkerij.github.io/platenkast/support.html )")
    }

    @Test func leavesOutAMissingVersion() {
        let expected = "Platenkast ( https://amsterdamse-software-makkerij.github.io/platenkast/support.html )"
        #expect(UserAgent.string(infoDictionary: [:]) == expected)
        #expect(UserAgent.string(infoDictionary: ["CFBundleShortVersionString": ""]) == expected)
        #expect(UserAgent.string(infoDictionary: nil) == expected)
    }

    @Test func appBundleSuppliesAVersion() {
        #expect(UserAgent.app.hasPrefix("Platenkast/"))
    }
}
